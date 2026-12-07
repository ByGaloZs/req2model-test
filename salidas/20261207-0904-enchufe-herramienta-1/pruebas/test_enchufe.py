"""Pruebas generadas automáticamente para Enchufe inteligente tipo Tasmota (enchufe)."""

import pytest

from req2model.transformacion import pasos


@pytest.fixture
def mqtt():
    with pasos.abrir_sesion(('stat/enchufe/POWER', 'stat/enchufe/RESULT', 'tele/enchufe/STATE', 'tele/enchufe/LWT')) as sesion:
        yield sesion


@pytest.mark.verifica('REQ-001')
def test_VER_001(mqtt):
    """Verifica REQ-001."""
    # Estado previo: apagado
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'OFF')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='OFF', plazo_ms=1000)
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'ON')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='ON', plazo_ms=1000)
