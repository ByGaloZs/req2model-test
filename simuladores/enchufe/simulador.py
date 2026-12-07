"""Enchufe simulado según la spec ``contrato-enchufe`` (documentación MQTT de Tasmota).

Se conecta al bróker con el usuario ``enchufe``, atiende ``cmnd/enchufe/POWER`` y
``cmnd/enchufe/TelePeriod``, y publica en ``stat/enchufe/RESULT``, ``stat/enchufe/POWER``,
``tele/enchufe/STATE`` (cada ``TelePeriod`` segundos) y ``tele/enchufe/LWT``. Atiende
además el tema del banco de pruebas ``sim/enchufe/control``. Con ``ENCHUFE_ERRORES``
se activan los errores inyectados de ``errores.md``.

    python simulador.py

Variables de entorno (por defecto, las de prueba de ``.env.example``):
``MQTT_HOST``, ``MQTT_PUERTO``, ``MQTT_ENCHUFE_CONTRASENA``, ``ENCHUFE_ERRORES`` y
``ENCHUFE_SALUD`` (archivo que existe mientras el simulador está conectado).
"""

from __future__ import annotations

import json
import logging
import os
import signal
import socket
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import paho.mqtt.client as mqtt

DISPOSITIVO = "enchufe"
CMND_POWER = f"cmnd/{DISPOSITIVO}/POWER"
STAT_POWER = f"stat/{DISPOSITIVO}/POWER"
STAT_RESULT = f"stat/{DISPOSITIVO}/RESULT"
TELE_LWT = f"tele/{DISPOSITIVO}/LWT"
CMND_TELEPERIOD = f"cmnd/{DISPOSITIVO}/TelePeriod"
TELE_STATE = f"tele/{DISPOSITIVO}/STATE"
SIM_CONTROL = f"sim/{DISPOSITIVO}/control"

# TelePeriod: 10 s por defecto en el simulador (300 en un Tasmota real) y de 10 a 3600.
TELEPERIOD_DEFECTO = 10
TELEPERIOD_MIN, TELEPERIOD_MAX = 10, 3600
# Tras ``desconectar`` en sim/enchufe/control, segundos hasta volver a conectarse.
RECONEXION = 2

ENCENDER = {"ON", "1"}
APAGAR = {"OFF", "0"}
CONMUTAR = {"TOGGLE", "2"}

# Errores inyectados implementados (ver errores.md). El contrato admite de E01 a E10.
ERRORES_IMPLEMENTADOS = {f"E{n:02d}" for n in range(1, 11)}
RETARDO_E01 = 2.0

log = logging.getLogger("enchufe")


@dataclass(frozen=True)
class Publicacion:
    tema: str
    carga: str
    retenido: bool = False


@dataclass(frozen=True)
class Respuesta:
    """Publicaciones que provoca un mensaje y cuánto esperar antes de enviarlas."""

    publicaciones: tuple[Publicacion, ...] = ()
    retardo: float = 0.0


def leer_errores(texto: str | None) -> frozenset[str]:
    """Lee ``ENCHUFE_ERRORES`` (``E01,E03``). Falla con un identificador desconocido."""
    ids = {parte.strip().upper() for parte in (texto or "").split(",") if parte.strip()}
    desconocidos = ids - ERRORES_IMPLEMENTADOS
    if desconocidos:
        raise ValueError(f"errores inyectados desconocidos: {sorted(desconocidos)}")
    return frozenset(ids)


class Enchufe:
    """Estado y reglas del enchufe, sin red: devuelve qué publicar ante cada orden."""

    def __init__(self, errores: frozenset[str] = frozenset()) -> None:
        self.encendido = False
        self.errores = errores
        # Periodo que se confirma y periodo con el que se publica STATE (difieren solo con E08).
        self.teleperiod = TELEPERIOD_DEFECTO
        self.periodo_telemetria = TELEPERIOD_DEFECTO

    @property
    def estado(self) -> str:
        return "ON" if self.encendido else "OFF"

    def _confirmacion(self) -> tuple[Publicacion, ...]:
        estado = Publicacion(STAT_POWER, self.estado, retenido="E07" in self.errores)
        if "E05" in self.errores:
            return (estado,)
        resultado = json.dumps({"POWER": self.estado}, separators=(",", ":"))
        return (Publicacion(STAT_RESULT, resultado), estado)

    def orden_power(self, carga: str) -> Respuesta:
        orden = carga.strip().upper()
        if orden == "" and "E06" in self.errores:
            orden = "TOGGLE"
        elif orden == "":
            # Consulta: informa del estado sin cambiarlo.
            return Respuesta(self._confirmacion())
        if "E04" in self.errores and orden in {"1", "0"}:
            return Respuesta()
        if orden in ENCENDER:
            self.encendido = True
        elif orden in APAGAR:
            if not (orden == "OFF" and "E02" in self.errores):
                self.encendido = False
        elif orden in CONMUTAR:
            self.encendido = True if "E03" in self.errores else not self.encendido
        else:
            # Orden desconocida: se ignora sin cambiar de estado.
            return Respuesta()
        retardo = RETARDO_E01 if "E01" in self.errores else 0.0
        return Respuesta(self._confirmacion(), retardo)

    def orden_teleperiod(self, carga: str) -> Respuesta:
        """Cambia el periodo de telemetría (entero de 10 a 3600) o lo consulta (carga vacía).

        Cualquier otra carga se ignora sin cambiar el periodo.
        """
        orden = carga.strip()
        if orden:
            if not orden.isdecimal():
                return Respuesta()
            try:
                periodo = int(orden)
            except ValueError:
                return Respuesta()
            if not TELEPERIOD_MIN <= periodo <= TELEPERIOD_MAX:
                return Respuesta()
            self.teleperiod = periodo
            if "E08" not in self.errores:
                self.periodo_telemetria = periodo
        resultado = json.dumps({"TelePeriod": self.teleperiod}, separators=(",", ":"))
        return Respuesta((Publicacion(STAT_RESULT, resultado),))

    def restablecer(self) -> None:
        """Vuelve al estado de arranque: relé apagado y ``TelePeriod`` por defecto.

        Lo pide la ejecución entre una prueba y la siguiente (``restablecer`` en
        ``sim/enchufe/control``). Los errores inyectados no cambian.
        """
        self.encendido = False
        self.teleperiod = TELEPERIOD_DEFECTO
        self.periodo_telemetria = TELEPERIOD_DEFECTO

    def telemetria(self, ahora: datetime, segundos_en_marcha: int) -> Publicacion:
        """Mensaje de ``tele/enchufe/STATE``: hora, tiempo en marcha y estado del relé."""
        dias, resto = divmod(segundos_en_marcha, 86400)
        horas, resto = divmod(resto, 3600)
        minutos, segundos = divmod(resto, 60)
        estado = {
            "Time": ahora.strftime("%Y-%m-%dT%H:%M:%S"),
            "Uptime": f"{dias}T{horas:02d}:{minutos:02d}:{segundos:02d}",
            "UptimeSec": segundos_en_marcha,
            "POWER": self.estado,
        }
        if "E09" in self.errores:
            del estado["POWER"]
        return Publicacion(TELE_STATE, json.dumps(estado, separators=(",", ":")))


class Simulador:
    """Conecta el ``Enchufe`` al bróker MQTT."""

    def __init__(
        self,
        host: str,
        puerto: int,
        contrasena: str,
        errores: frozenset[str] = frozenset(),
        archivo_salud: Path | None = None,
    ) -> None:
        self.host = host
        self.puerto = puerto
        self.enchufe = Enchufe(errores)
        self.archivo_salud = archivo_salud
        self.inicio = time.monotonic()
        self._parar = threading.Event()
        self._cambio_periodo = threading.Event()
        self.cliente = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2, client_id=DISPOSITIVO, protocol=mqtt.MQTTv311
        )
        self.cliente.username_pw_set(DISPOSITIVO, contrasena)
        if "E10" not in errores:
            self.cliente.will_set(TELE_LWT, "Offline", qos=1, retain=True)
        self._mid_limpieza: int | None = None
        self.cliente.reconnect_delay_set(min_delay=RECONEXION, max_delay=RECONEXION)
        self.cliente.on_connect = self._al_conectar
        self.cliente.on_disconnect = self._al_desconectar
        self.cliente.on_publish = self._al_publicar
        self.cliente.message_callback_add(CMND_POWER, self._al_recibir_power)
        self.cliente.message_callback_add(CMND_TELEPERIOD, self._al_recibir_teleperiod)
        self.cliente.message_callback_add(SIM_CONTROL, self._al_recibir_control)

    def _al_conectar(self, cliente, _datos, _flags, codigo, _props) -> None:
        if codigo.is_failure:
            log.error("el bróker rechazó la conexión: %s", codigo)
            return
        cliente.subscribe([(CMND_POWER, 1), (CMND_TELEPERIOD, 1), (SIM_CONTROL, 1)])
        cliente.publish(TELE_LWT, "Online", qos=1, retain=True)
        # Borra un stat/enchufe/POWER retenido que haya dejado E07 en una ejecución anterior
        # (Tasmota también lo borra con PowerRetain 0). El simulador se da por sano cuando el
        # bróker lo confirma, para que ninguna prueba reciba este mensaje vacío.
        self._mid_limpieza = cliente.publish(STAT_POWER, "", qos=1, retain=True).mid
        log.info("conectado a %s:%s", self.host, self.puerto)

    def _al_publicar(self, _cliente, _datos, mid, _codigo, _props) -> None:
        if mid == self._mid_limpieza and self.archivo_salud:
            self.archivo_salud.touch()

    def _al_desconectar(self, _cliente, _datos, _flags, codigo, _props) -> None:
        if self.archivo_salud:
            self.archivo_salud.unlink(missing_ok=True)
        log.info("desconectado: %s", codigo)

    def _al_recibir_power(self, _cliente, _datos, mensaje: mqtt.MQTTMessage) -> None:
        carga = mensaje.payload.decode("utf-8", errors="replace")
        self.enviar(self.enchufe.orden_power(carga))

    def _al_recibir_teleperiod(self, _cliente, _datos, mensaje: mqtt.MQTTMessage) -> None:
        carga = mensaje.payload.decode("utf-8", errors="replace")
        respuesta = self.enchufe.orden_teleperiod(carga)
        self.enviar(respuesta)
        if carga.strip() and respuesta.publicaciones:
            # Periodo aceptado (aunque sea el mismo): se vuelve a contar desde ahora.
            self._cambio_periodo.set()

    def _al_recibir_control(self, _cliente, _datos, mensaje: mqtt.MQTTMessage) -> None:
        orden = mensaje.payload.decode("utf-8", errors="replace").strip()
        if orden == "desconectar":
            self.cortar_conexion()
        elif orden == "restablecer":
            self.enchufe.restablecer()
            # El periodo vuelve a contar desde ahora, como al cambiar TelePeriod.
            self._cambio_periodo.set()

    def cortar_conexion(self) -> None:
        """Cierra la conexión TCP sin DISCONNECT: el bróker publica la última voluntad.

        paho detecta la conexión perdida y vuelve a conectarse a los ``RECONEXION`` segundos.
        """
        conexion = self.cliente.socket()
        if conexion is not None:
            log.info("control: desconexión sin DISCONNECT")
            conexion.shutdown(socket.SHUT_RDWR)

    def _bucle_telemetria(self) -> None:
        """Publica ``tele/enchufe/STATE`` cada ``TelePeriod`` segundos mientras está conectado."""
        while not self._parar.is_set():
            if self._cambio_periodo.wait(self.enchufe.periodo_telemetria):
                self._cambio_periodo.clear()
                continue
            if self._parar.is_set():
                break
            if self.cliente.is_connected():
                segundos = int(time.monotonic() - self.inicio)
                p = self.enchufe.telemetria(datetime.now(), segundos)
                self.cliente.publish(p.tema, p.carga, qos=1, retain=p.retenido)

    def enviar(self, respuesta: Respuesta) -> None:
        def publicar() -> None:
            for p in respuesta.publicaciones:
                self.cliente.publish(p.tema, p.carga, qos=1, retain=p.retenido)

        if respuesta.retardo > 0:
            threading.Timer(respuesta.retardo, publicar).start()
        else:
            publicar()

    def detener(self) -> None:
        """Parada ordenada: anuncia ``Offline`` (como Tasmota al reiniciar) y desconecta.

        Se llama desde el manejador de señales, en el mismo hilo que el bucle de red:
        no espera la confirmación, porque el bucle no puede avanzar mientras tanto. paho
        envía los paquetes en orden, así que el PUBLISH sale antes que el DISCONNECT.
        """
        self._parar.set()
        self._cambio_periodo.set()
        self.cliente.publish(TELE_LWT, "Offline", qos=1, retain=True)
        self.cliente.disconnect()

    def ejecutar(self) -> None:
        threading.Thread(target=self._bucle_telemetria, name="telemetria", daemon=True).start()
        self.cliente.connect_async(self.host, self.puerto)
        self.cliente.loop_forever(retry_first_connection=True)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    salud = os.environ.get("ENCHUFE_SALUD", "/tmp/enchufe-conectado")
    simulador = Simulador(
        host=os.environ.get("MQTT_HOST", "localhost"),
        puerto=int(os.environ.get("MQTT_PUERTO", "1883")),
        contrasena=os.environ.get("MQTT_ENCHUFE_CONTRASENA", "enchufe-prueba-local"),
        errores=leer_errores(os.environ.get("ENCHUFE_ERRORES")),
        archivo_salud=Path(salud) if salud else None,
    )
    signal.signal(signal.SIGTERM, lambda *_: simulador.detener())
    signal.signal(signal.SIGINT, lambda *_: simulador.detener())
    simulador.ejecutar()


if __name__ == "__main__":
    main()
