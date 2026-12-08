"""Devuelve el simulador a su estado de arranque antes de cada prueba (cambio ``restablece-simulador``).

Las pruebas de una corrida se ejecutan una detrás de otra contra el mismo simulador: sin
esto, una prueba que cambia ``TelePeriod`` o enciende el relé cambia el resultado de la
siguiente. Vale igual para las pruebas de la herramienta y para las de la referencia,
porque lo hace el plugin de la ejecución y no el código generado. Cada dispositivo tiene su
banco de pruebas (``BANCOS``): el enchufe y la cerradura. **Sin IA.**
"""

from __future__ import annotations

import json
import os
import queue
import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass

import paho.mqtt.client as mqtt

from ..transformacion.pasos import DEFAULT_CONTRASENA_PRUEBAS, DEFAULT_HOST, DEFAULT_PUERTO

CONTROL, LWT = "sim/enchufe/control", "tele/enchufe/LWT"
CMND_TELEPERIOD, STAT_RESULT = "cmnd/enchufe/TelePeriod", "stat/enchufe/RESULT"
CERRADURA_CONTROL, CERRADURA_DISPONIBILIDAD = "sim/cerradura/control", "cerradura/availability"
CERRADURA_ESTADO = "cerradura/state"
# Respuesta a la consulta de TelePeriod tras restablecer. Se confirma con TelePeriod y no
# con POWER porque ningún error inyectado cambia esta respuesta, y E06 sí cambia la
# consulta de POWER (la convierte en TOGGLE).
TELEPERIOD_ARRANQUE = {"TelePeriod": 10}
INTENTOS = 3
PLAZO_CONEXION_S = 5.0
PLAZO_ONLINE_S = 10.0
PLAZO_RESPUESTA_S = 3.0


def es_arranque(carga: str) -> bool:
    """Si ``carga`` (de ``stat/enchufe/RESULT``) confirma el ``TelePeriod`` de arranque."""
    try:
        return json.loads(carga) == TELEPERIOD_ARRANQUE
    except ValueError:
        return False


def es_bloqueada(carga: str) -> bool:
    """Si ``carga`` (de ``cerradura/state``) es el estado de arranque de la cerradura."""
    return carga == "LOCKED"


@dataclass(frozen=True)
class Banco:
    """Cómo se restablece y se confirma el simulador de un dispositivo.

    Se espera ``conectado`` en el tema ``disponibilidad``, se publican ``ordenes`` en orden y
    se esperan ``confirmaciones`` mensajes en ``confirmacion`` que cumplan ``confirma``.
    """

    disponibilidad: str
    conectado: str
    ordenes: tuple[tuple[str, str], ...]
    confirmacion: str
    confirma: Callable[[str], bool]
    confirmaciones: int = 1


BANCOS = {
    # Se confirma con la consulta de TelePeriod: ningún error inyectado cambia su respuesta.
    "enchufe": Banco(LWT, "Online", ((CONTROL, "restablecer"), (CMND_TELEPERIOD, "")), STAT_RESULT, es_arranque),
    # La cerradura no tiene consultas: ``restablecer`` publica ``LOCKED`` (ningún error inyectado
    # lo cambia). Un ``LOCKED`` de una orden anterior puede llegar justo antes del primero, así
    # que se publica dos veces y se esperan dos: el segundo solo llega si el primero ya se procesó.
    "cerradura": Banco(
        CERRADURA_DISPONIBILIDAD,
        "online",
        ((CERRADURA_CONTROL, "restablecer"), (CERRADURA_CONTROL, "restablecer")),
        CERRADURA_ESTADO,
        es_bloqueada,
        confirmaciones=2,
    ),
}


class SimuladorNoRestablecido(RuntimeError):
    """No se pudo confirmar que el simulador volvió al estado de arranque."""


class Restablecedor:
    """Cliente MQTT del usuario ``pruebas`` que se reutiliza en toda la sesión de pytest."""

    def __init__(self, dispositivo: str = "enchufe") -> None:
        if dispositivo not in BANCOS:
            raise SimuladorNoRestablecido(f"no se sabe restablecer el simulador {dispositivo!r}")
        self.banco = BANCOS[dispositivo]
        self.lwt: str | None = None
        self._cambio_lwt = threading.Condition()
        self._resultado: queue.Queue[str] = queue.Queue()
        self.cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"restablecer-{uuid.uuid4().hex[:8]}")
        self.cliente.username_pw_set("pruebas", os.environ.get("MQTT_PRUEBAS_CONTRASENA", DEFAULT_CONTRASENA_PRUEBAS))
        conectado = threading.Event()
        self.cliente.on_connect = lambda _c, _u, _f, codigo, _p: None if codigo.is_failure else conectado.set()
        self.cliente.on_message = self._al_recibir
        self.cliente.connect(
            os.environ.get("MQTT_HOST", DEFAULT_HOST), int(os.environ.get("MQTT_PUERTO", str(DEFAULT_PUERTO)))
        )
        self.cliente.loop_start()
        if not conectado.wait(PLAZO_CONEXION_S):
            self.cerrar()
            raise SimuladorNoRestablecido("el bróker no aceptó al usuario pruebas")
        self.cliente.subscribe([(self.banco.disponibilidad, 1), (self.banco.confirmacion, 1)])

    def _al_recibir(self, _cliente, _datos, mensaje: mqtt.MQTTMessage) -> None:
        carga = mensaje.payload.decode("utf-8", errors="replace")
        if mensaje.topic == self.banco.disponibilidad:
            with self._cambio_lwt:
                self.lwt = carga
                self._cambio_lwt.notify_all()
        elif mensaje.topic == self.banco.confirmacion:
            self._resultado.put(carga)

    def _esperar_online(self) -> bool:
        with self._cambio_lwt:
            return self._cambio_lwt.wait_for(lambda: self.lwt == self.banco.conectado, PLAZO_ONLINE_S)

    def restablecer(self) -> None:
        """Espera a que el simulador esté conectado, publica ``restablecer`` y lo confirma.

        En el enchufe se confirma con una consulta de ``TelePeriod``: el simulador atiende en orden
        los mensajes de un mismo cliente, así que la respuesta ``{"TelePeriod":10}`` llega después
        de haber restablecido. No se consulta ``POWER``: con el error inyectado E06 esa consulta
        conmuta el relé. En la cerradura se confirma con el ``LOCKED`` que publica ``restablecer``.
        Si el simulador se estaba desconectando (prueba de última voluntad), la orden se pierde y
        se reintenta.
        """
        for _ in range(INTENTOS):
            if not self._esperar_online():
                continue
            while not self._resultado.empty():
                self._resultado.get_nowait()
            for tema, carga in self.banco.ordenes:
                self.cliente.publish(tema, carga, qos=1).wait_for_publish(PLAZO_CONEXION_S)
            pendientes = self.banco.confirmaciones
            limite = time.monotonic() + PLAZO_RESPUESTA_S
            while (restante := limite - time.monotonic()) > 0:
                try:
                    if self.banco.confirma(self._resultado.get(timeout=restante)):
                        pendientes -= 1
                        if pendientes == 0:
                            return
                except queue.Empty:
                    break
        raise SimuladorNoRestablecido(f"el simulador no confirmó 'restablecer' tras {INTENTOS} intentos")

    def cerrar(self) -> None:
        self.cliente.disconnect()
        self.cliente.loop_stop()
