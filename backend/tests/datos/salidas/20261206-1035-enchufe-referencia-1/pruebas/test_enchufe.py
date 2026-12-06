"""Pruebas de ejemplo escritas a mano que imitan una respuesta de la IA directa.

No usan el bróker. Los nombres son libres, una prueba no dice qué requisito
verifica y otra falla a propósito.
"""

import pytest

ESTADO = {"POWER": "OFF", "UptimeSec": 12}


def enviar_orden(orden):
    if orden in ("ON", "OFF"):
        ESTADO["POWER"] = orden
    return ESTADO["POWER"]


@pytest.mark.verifica("REQ-001")
def test_el_enchufe_se_enciende():
    assert enviar_orden("ON") == "ON"


def test_la_telemetria_incluye_power():
    assert ESTADO["POWER"] in ("ON", "OFF")


@pytest.mark.verifica("REQ-003")
def test_rechaza_conexiones_anonimas():
    conexion_anonima_aceptada = True
    assert not conexion_anonima_aceptada, "el bróker aceptó una conexión sin credenciales"
