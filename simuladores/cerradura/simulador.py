"""Cerradura simulada según la integración MQTT Lock de Home Assistant (cambio ``cerradura-evaluacion``).

Se conecta al bróker con el usuario ``cerradura``, atiende ``cerradura/set`` (órdenes JSON
con acción y código) y publica en ``cerradura/state`` (retenido) y ``cerradura/availability``
(retenido, con ``offline`` como última voluntad). Atiende además el tema del banco de
pruebas ``sim/cerradura/control``. Con ``CERRADURA_ERRORES`` se activan los errores
inyectados de ``errores.md``.

    python simulador.py

Variables de entorno (por defecto, las de prueba de ``.env.example``):
``MQTT_HOST``, ``MQTT_PUERTO``, ``MQTT_CERRADURA_CONTRASENA``, ``CERRADURA_ERRORES`` y
``CERRADURA_SALUD`` (archivo que existe mientras el simulador está conectado).
"""

from __future__ import annotations

import json
import logging
import os
import signal
import socket
import threading
from dataclasses import dataclass
from pathlib import Path

import paho.mqtt.client as mqtt

DISPOSITIVO = "cerradura"
SET = f"{DISPOSITIVO}/set"
STATE = f"{DISPOSITIVO}/state"
AVAILABILITY = f"{DISPOSITIVO}/availability"
SIM_CONTROL = f"sim/{DISPOSITIVO}/control"

# Valores por defecto de Home Assistant (payload_lock, state_locked, payload_available…).
LOCK, UNLOCK = "LOCK", "UNLOCK"
LOCKED, UNLOCKED, LOCKING, UNLOCKING = "LOCKED", "UNLOCKED", "LOCKING", "UNLOCKING"
ONLINE, OFFLINE = "online", "offline"

# Código del banco de pruebas (code_format ^\d{4}$).
CODIGO = "1234"
# Segundos que tarda el cerrojo en moverse.
MOVIMIENTO = 1.0
# Tras ``desconectar`` en sim/cerradura/control, segundos hasta volver a conectarse.
RECONEXION = 2

ERRORES_IMPLEMENTADOS = {"E01", "E02", "E03", "E04", "E05", "E06"}
MOVIMIENTO_E01 = 4.0

log = logging.getLogger("cerradura")


@dataclass(frozen=True)
class Publicacion:
    tema: str
    carga: str
    retenido: bool = False


@dataclass(frozen=True)
class Movimiento:
    """Lo que provoca una orden aceptada: estado intermedio ya, y estado final tras ``retardo``."""

    intermedio: Publicacion | None
    final: Publicacion
    retardo: float


def leer_errores(texto: str | None) -> frozenset[str]:
    """Lee ``CERRADURA_ERRORES`` (``E01,E03``). Falla con un identificador desconocido."""
    ids = {parte.strip().upper() for parte in (texto or "").split(",") if parte.strip()}
    desconocidos = ids - ERRORES_IMPLEMENTADOS
    if desconocidos:
        raise ValueError(f"errores inyectados desconocidos: {sorted(desconocidos)}")
    return frozenset(ids)


class Cerradura:
    """Estado y reglas de la cerradura, sin red: devuelve qué publicar ante cada orden."""

    def __init__(self, errores: frozenset[str] = frozenset()) -> None:
        self.errores = errores
        self.bloqueada = True

    @property
    def estado(self) -> str:
        return LOCKED if self.bloqueada else UNLOCKED

    def publicacion_estado(self, estado: str) -> Publicacion:
        return Publicacion(STATE, estado, retenido="E03" not in self.errores)

    def accion_de(self, carga: str) -> str | None:
        """La acción de una orden válida con el código correcto, o ``None`` si se ignora."""
        try:
            orden = json.loads(carga)
        except ValueError:
            return None
        if not isinstance(orden, dict):
            return None
        accion = orden.get("action")
        if orden.get("code") != CODIGO and not ("E02" in self.errores and accion == UNLOCK):
            return None
        if accion in (LOCK, UNLOCK):
            return accion
        if "E06" in self.errores and isinstance(accion, str):
            return UNLOCK
        return None

    def orden(self, carga: str) -> Movimiento | None:
        accion = self.accion_de(carga)
        if accion is None:
            return None
        intermedio, final = (LOCKING, LOCKED) if accion == LOCK else (UNLOCKING, UNLOCKED)
        retardo = MOVIMIENTO_E01 if "E01" in self.errores and accion == LOCK else MOVIMIENTO
        return Movimiento(
            None if "E05" in self.errores else self.publicacion_estado(intermedio),
            self.publicacion_estado(final),
            retardo,
        )

    def completar(self, final: Publicacion) -> None:
        self.bloqueada = final.carga == LOCKED

    def restablecer(self) -> Publicacion:
        """Vuelve al estado de arranque (bloqueada) y devuelve el estado que hay que publicar."""
        self.bloqueada = True
        return self.publicacion_estado(LOCKED)


class Simulador:
    """Conecta la ``Cerradura`` al bróker MQTT."""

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
        self.cerradura = Cerradura(errores)
        self.archivo_salud = archivo_salud
        self._lock = threading.Lock()
        # Cada orden aceptada o ``restablecer`` invalida el movimiento en curso.
        self._movimiento = 0
        self._mid_arranque: int | None = None
        self.cliente = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2, client_id=DISPOSITIVO, protocol=mqtt.MQTTv311
        )
        self.cliente.username_pw_set(DISPOSITIVO, contrasena)
        if "E04" not in errores:
            self.cliente.will_set(AVAILABILITY, OFFLINE, qos=1, retain=True)
        self.cliente.reconnect_delay_set(min_delay=RECONEXION, max_delay=RECONEXION)
        self.cliente.on_connect = self._al_conectar
        self.cliente.on_disconnect = self._al_desconectar
        self.cliente.on_publish = self._al_publicar
        self.cliente.message_callback_add(SET, self._al_recibir_orden)
        self.cliente.message_callback_add(SIM_CONTROL, self._al_recibir_control)

    def _publicar(self, p: Publicacion):
        return self.cliente.publish(p.tema, p.carga, qos=1, retain=p.retenido)

    def _al_conectar(self, cliente, _datos, _flags, codigo, _props) -> None:
        if codigo.is_failure:
            log.error("el bróker rechazó la conexión: %s", codigo)
            return
        cliente.subscribe([(SET, 1), (SIM_CONTROL, 1)])
        cliente.publish(AVAILABILITY, ONLINE, qos=1, retain=True)
        estado = self.cerradura.publicacion_estado(self.cerradura.estado)
        if not estado.retenido:
            # Borra el estado retenido que haya dejado una ejecución sin E03.
            cliente.publish(STATE, "", qos=1, retain=True)
        # Sano cuando el bróker confirma el estado de arranque: así ninguna prueba lo recibe tarde.
        self._mid_arranque = self._publicar(estado).mid
        log.info("conectado a %s:%s", self.host, self.puerto)

    def _al_publicar(self, _cliente, _datos, mid, _codigo, _props) -> None:
        if mid == self._mid_arranque and self.archivo_salud:
            self.archivo_salud.touch()

    def _al_desconectar(self, _cliente, _datos, _flags, codigo, _props) -> None:
        if self.archivo_salud:
            self.archivo_salud.unlink(missing_ok=True)
        log.info("desconectado: %s", codigo)

    def _al_recibir_orden(self, _cliente, _datos, mensaje: mqtt.MQTTMessage) -> None:
        movimiento = self.cerradura.orden(mensaje.payload.decode("utf-8", errors="replace"))
        if movimiento is None:
            return
        with self._lock:
            self._movimiento += 1
            numero = self._movimiento
        if movimiento.intermedio:
            self._publicar(movimiento.intermedio)

        def terminar() -> None:
            with self._lock:
                if numero != self._movimiento:
                    return
                self.cerradura.completar(movimiento.final)
            self._publicar(movimiento.final)

        temporizador = threading.Timer(movimiento.retardo, terminar)
        temporizador.daemon = True
        temporizador.start()

    def _al_recibir_control(self, _cliente, _datos, mensaje: mqtt.MQTTMessage) -> None:
        orden = mensaje.payload.decode("utf-8", errors="replace").strip()
        if orden == "desconectar":
            self.cortar_conexion()
        elif orden == "restablecer":
            with self._lock:
                self._movimiento += 1
                estado = self.cerradura.restablecer()
            self._publicar(estado)

    def cortar_conexion(self) -> None:
        """Cierra la conexión TCP sin DISCONNECT: el bróker publica la última voluntad."""
        conexion = self.cliente.socket()
        if conexion is not None:
            log.info("control: desconexión sin DISCONNECT")
            conexion.shutdown(socket.SHUT_RDWR)

    def detener(self) -> None:
        """Parada ordenada: anuncia ``offline`` y desconecta (sin esperar, ver el enchufe)."""
        self.cliente.publish(AVAILABILITY, OFFLINE, qos=1, retain=True)
        self.cliente.disconnect()

    def ejecutar(self) -> None:
        self.cliente.connect_async(self.host, self.puerto)
        self.cliente.loop_forever(retry_first_connection=True)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    salud = os.environ.get("CERRADURA_SALUD", "/tmp/cerradura-conectada")
    simulador = Simulador(
        host=os.environ.get("MQTT_HOST", "localhost"),
        puerto=int(os.environ.get("MQTT_PUERTO", "1883")),
        contrasena=os.environ.get("MQTT_CERRADURA_CONTRASENA", "cerradura-prueba-local"),
        errores=leer_errores(os.environ.get("CERRADURA_ERRORES")),
        archivo_salud=Path(salud) if salud else None,
    )
    signal.signal(signal.SIGTERM, lambda *_: simulador.detener())
    signal.signal(signal.SIGINT, lambda *_: simulador.detener())
    simulador.ejecutar()


if __name__ == "__main__":
    main()
