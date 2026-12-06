"""Pruebas de ejemplo escritas a mano: doble de las que generará la transformación.

No usan el bróker. Hablan con un enchufe de juguete que está en este archivo, para
poder probar la ejecución y el informe sin el resto del flujo. ``test_VER_003``
falla a propósito.
"""

import pytest


class EnchufeDeJuguete:
    """Responde como el enchufe del ejemplo, con un defecto: admite conexiones anónimas."""

    def __init__(self):
        self.potencia = "OFF"

    def publicar(self, tema, mensaje):
        """Devuelve los mensajes que el enchufe publicaría como respuesta."""
        if tema == "cmnd/enchufe/POWER" and mensaje in ("ON", "OFF"):
            self.potencia = mensaje
            return {"stat/enchufe/POWER": mensaje}
        return {}

    def telemetria(self):
        return {"POWER": self.potencia, "UptimeSec": 12}

    def acepta_conexion_sin_credenciales(self):
        return True


@pytest.fixture
def enchufe():
    return EnchufeDeJuguete()


@pytest.mark.verifica("REQ-001")
def test_VER_001(enchufe):
    enchufe.publicar("cmnd/enchufe/POWER", "OFF")
    respuesta = enchufe.publicar("cmnd/enchufe/POWER", "ON")
    assert respuesta.get("stat/enchufe/POWER") == "ON"


@pytest.mark.verifica("REQ-002")
def test_VER_002(enchufe):
    estado = enchufe.telemetria()
    assert estado["POWER"] in ("ON", "OFF")
    assert estado["UptimeSec"] >= 0


@pytest.mark.verifica("REQ-003")
def test_VER_003(enchufe):
    assert not enchufe.acepta_conexion_sin_credenciales(), "el bróker aceptó una conexión sin credenciales"
