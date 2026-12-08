"""Herramientas comunes de las pruebas del simulador.

Las pruebas marcadas ``broker`` necesitan el bróker del Compose **sin** el servicio
``cerradura`` (cada prueba arranca su propio simulador):

    docker compose up --build --wait broker
"""

from __future__ import annotations

import os
import queue
import signal
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

import paho.mqtt.client as mqtt
import pytest

HOST = os.environ.get("MQTT_HOST", "localhost")
PUERTO = int(os.environ.get("MQTT_PUERTO", "1883"))
PRUEBAS_CONTRASENA = os.environ.get("MQTT_PRUEBAS_CONTRASENA", "pruebas-prueba-local")
CERRADURA_CONTRASENA = os.environ.get("MQTT_CERRADURA_CONTRASENA", "cerradura-prueba-local")
SIMULADOR = Path(__file__).resolve().parents[1] / "simulador.py"
PLAZO = 5.0


class ClientePruebas:
    """Doble de las pruebas generadas: un cliente paho con el usuario ``pruebas``."""

    def __init__(self) -> None:
        self.mensajes: queue.Queue[tuple[float, str, str, bool]] = queue.Queue()
        self.cliente = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"pruebas-{uuid.uuid4().hex[:8]}",
            protocol=mqtt.MQTTv5,
        )
        self.cliente.username_pw_set("pruebas", PRUEBAS_CONTRASENA)
        conectado = threading.Event()
        self.cliente.on_connect = lambda *_a: conectado.set()
        self.cliente.on_message = lambda _c, _u, m: self.mensajes.put(
            (time.monotonic(), m.topic, m.payload.decode(), m.retain)
        )
        self.cliente.connect(HOST, PUERTO)
        self.cliente.loop_start()
        assert conectado.wait(PLAZO), "el bróker no aceptó al usuario pruebas"

    def suscribir(self, *temas: str) -> None:
        suscrito = threading.Event()
        self.cliente.on_subscribe = lambda *_a: suscrito.set()
        self.cliente.subscribe([(t, 1) for t in temas])
        assert suscrito.wait(PLAZO)

    def publicar(self, tema: str, carga: str) -> float:
        """Publica con QoS 1, espera la confirmación y devuelve el instante de envío."""
        instante = time.monotonic()
        self.cliente.publish(tema, carga, qos=1).wait_for_publish(PLAZO)
        return instante

    def esperar(self, tema: str, carga: str | None = None, plazo: float = PLAZO):
        """Devuelve el primer mensaje de ``tema`` (con ``carga``, si se da) antes del plazo, o None."""
        limite = time.monotonic() + plazo
        while (restante := limite - time.monotonic()) > 0:
            try:
                instante, t, c, retenido = self.mensajes.get(timeout=restante)
            except queue.Empty:
                break
            if t == tema and (carga is None or c == carga):
                return instante, c, retenido
        return None

    def vaciar(self) -> None:
        while not self.mensajes.empty():
            self.mensajes.get_nowait()

    def cerrar(self) -> None:
        self.cliente.disconnect()
        self.cliente.loop_stop()


class ProcesoSimulador:
    def __init__(self, errores: str, salud: Path) -> None:
        entorno = {
            **os.environ,
            "MQTT_HOST": HOST,
            "MQTT_PUERTO": str(PUERTO),
            "MQTT_CERRADURA_CONTRASENA": CERRADURA_CONTRASENA,
            "CERRADURA_ERRORES": errores,
            "CERRADURA_SALUD": str(salud),
        }
        self.proceso = subprocess.Popen([sys.executable, str(SIMULADOR)], env=entorno)
        limite = time.monotonic() + 10
        while not salud.exists():
            assert self.proceso.poll() is None, "el simulador terminó al arrancar"
            assert time.monotonic() < limite, "el simulador no se conectó al bróker"
            time.sleep(0.05)

    def matar(self) -> None:
        """Termina el proceso sin DISCONNECT, como una pérdida de conexión."""
        self.proceso.send_signal(signal.SIGKILL)
        self.proceso.wait(PLAZO)

    def parar(self) -> None:
        if self.proceso.poll() is None:
            self.proceso.terminate()
            self.proceso.wait(PLAZO)


@pytest.fixture
def pruebas():
    cliente = ClientePruebas()
    yield cliente
    cliente.cerrar()


@pytest.fixture
def arrancar_simulador(tmp_path):
    """Arranca el simulador con los errores dados (``""`` para el correcto)."""
    procesos: list[ProcesoSimulador] = []

    def arrancar(errores: str = "") -> ProcesoSimulador:
        proceso = ProcesoSimulador(errores, tmp_path / f"salud-{len(procesos)}")
        procesos.append(proceso)
        return proceso

    yield arrancar
    for proceso in procesos:
        proceso.parar()
