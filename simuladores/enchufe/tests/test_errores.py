"""Errores inyectados (``errores.md``): cada uno muestra su fallo y no cambia el resto."""

import pytest

pytestmark = pytest.mark.broker

POWER = "stat/enchufe/POWER"


def test_e01_retrasa_la_confirmacion_dos_segundos(arrancar_simulador, pruebas):
    arrancar_simulador("E01")
    pruebas.suscribir(POWER)
    enviado = pruebas.publicar("cmnd/enchufe/POWER", "ON")
    assert pruebas.esperar(POWER, plazo=1) is None, "con E01 la confirmación no debe llegar antes de 1 s"
    estado = pruebas.esperar(POWER, "ON", plazo=3)
    assert estado, "con E01 la confirmación debe llegar"
    assert 1.8 <= estado[0] - enviado < 3


def test_e01_no_cambia_la_consulta_ni_la_orden_desconocida(arrancar_simulador, pruebas):
    arrancar_simulador("E01")
    pruebas.suscribir(POWER)
    enviado = pruebas.publicar("cmnd/enchufe/POWER", "")
    estado = pruebas.esperar(POWER, "OFF", plazo=1)
    assert estado and estado[0] - enviado < 1, "la consulta no debe retrasarse"
    pruebas.publicar("cmnd/enchufe/POWER", "ENCIENDE")
    assert pruebas.esperar(POWER, plazo=3) is None
