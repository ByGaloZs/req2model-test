"""Enchufe simulado según la spec ``contrato-enchufe`` (documentación MQTT de Tasmota).

Se conecta al bróker con el usuario ``enchufe``, atiende ``cmnd/enchufe/POWER`` y
publica en ``stat/enchufe/RESULT``, ``stat/enchufe/POWER`` y ``tele/enchufe/LWT``.
Con ``ENCHUFE_ERRORES`` se activan los errores inyectados de ``errores.md``.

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
import threading
from dataclasses import dataclass
from pathlib import Path

import paho.mqtt.client as mqtt

DISPOSITIVO = "enchufe"
CMND_POWER = f"cmnd/{DISPOSITIVO}/POWER"
STAT_POWER = f"stat/{DISPOSITIVO}/POWER"
STAT_RESULT = f"stat/{DISPOSITIVO}/RESULT"
TELE_LWT = f"tele/{DISPOSITIVO}/LWT"

ENCENDER = {"ON", "1"}
APAGAR = {"OFF", "0"}
CONMUTAR = {"TOGGLE", "2"}

# Errores inyectados implementados (ver errores.md). El contrato admite de E01 a E10.
ERRORES_IMPLEMENTADOS = {"E01"}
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

    @property
    def estado(self) -> str:
        return "ON" if self.encendido else "OFF"

    def _confirmacion(self) -> tuple[Publicacion, ...]:
        return (
            Publicacion(STAT_RESULT, json.dumps({"POWER": self.estado}, separators=(",", ":"))),
            Publicacion(STAT_POWER, self.estado),
        )

    def orden_power(self, carga: str) -> Respuesta:
        orden = carga.strip().upper()
        if orden == "":
            # Consulta: informa del estado sin cambiarlo.
            return Respuesta(self._confirmacion())
        if orden in ENCENDER:
            self.encendido = True
        elif orden in APAGAR:
            self.encendido = False
        elif orden in CONMUTAR:
            self.encendido = not self.encendido
        else:
            # Orden desconocida: se ignora sin cambiar de estado.
            return Respuesta()
        retardo = RETARDO_E01 if "E01" in self.errores else 0.0
        return Respuesta(self._confirmacion(), retardo)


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
        self.cliente = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2, client_id=DISPOSITIVO, protocol=mqtt.MQTTv311
        )
        self.cliente.username_pw_set(DISPOSITIVO, contrasena)
        self.cliente.will_set(TELE_LWT, "Offline", qos=1, retain=True)
        self.cliente.reconnect_delay_set(min_delay=1, max_delay=2)
        self.cliente.on_connect = self._al_conectar
        self.cliente.on_disconnect = self._al_desconectar
        self.cliente.message_callback_add(CMND_POWER, self._al_recibir_power)

    def _al_conectar(self, cliente, _datos, _flags, codigo, _props) -> None:
        if codigo.is_failure:
            log.error("el bróker rechazó la conexión: %s", codigo)
            return
        cliente.subscribe(CMND_POWER, qos=1)
        cliente.publish(TELE_LWT, "Online", qos=1, retain=True)
        if self.archivo_salud:
            self.archivo_salud.touch()
        log.info("conectado a %s:%s", self.host, self.puerto)

    def _al_desconectar(self, _cliente, _datos, _flags, codigo, _props) -> None:
        if self.archivo_salud:
            self.archivo_salud.unlink(missing_ok=True)
        log.info("desconectado: %s", codigo)

    def _al_recibir_power(self, _cliente, _datos, mensaje: mqtt.MQTTMessage) -> None:
        carga = mensaje.payload.decode("utf-8", errors="replace")
        self.enviar(self.enchufe.orden_power(carga))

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
        self.cliente.publish(TELE_LWT, "Offline", qos=1, retain=True)
        self.cliente.disconnect()

    def ejecutar(self) -> None:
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
