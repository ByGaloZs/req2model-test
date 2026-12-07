"""Pruebas generadas automáticamente para Enchufe inteligente (enchufe)."""

import pytest

from req2model.transformacion import pasos


@pytest.fixture
def mqtt():
    with pasos.abrir_sesion(('stat/enchufe/POWER', 'stat/enchufe/RESULT', 'tele/enchufe/STATE', 'tele/enchufe/LWT')) as sesion:
        yield sesion


@pytest.mark.verifica('REQ-001')
def test_VER_001(mqtt):
    """Verifica REQ-001."""
    # Estado previo: rele_apagado
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'OFF')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='OFF', plazo_ms=1000)
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'ON')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='ON', plazo_ms=999)


@pytest.mark.verifica('REQ-002')
def test_VER_002(mqtt):
    """Verifica REQ-002."""
    # Estado previo: teleperiod_configurado
    pasos.publicar(mqtt, 'cmnd/enchufe/TelePeriod', '10')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/RESULT', plazo_ms=1000)
    pasos.periodicidad(mqtt, 'tele/enchufe/STATE', periodo_ms=10000, tolerancia_ms=1500, repeticiones=3)
    pasos.esperar_mensaje(mqtt, 'tele/enchufe/STATE', plazo_ms=12000)
    pasos.comparar_contenido(mqtt, 'tele/enchufe/STATE', [{'campo': 'POWER', 'uno_de': ['ON', 'OFF']}])


@pytest.mark.verifica('REQ-003')
def test_VER_003(mqtt):
    """Verifica REQ-003."""
    pasos.conectar_sin_credenciales(mqtt)


@pytest.mark.verifica('REQ-005')
def test_VER_005(mqtt):
    """Verifica REQ-005."""
    # Estado previo: rele_encendido
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'ON')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='ON', plazo_ms=1000)
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'OFF')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='OFF', plazo_ms=1000)


@pytest.mark.verifica('REQ-006')
def test_VER_006a(mqtt):
    """Verifica REQ-006."""
    # Estado previo: rele_apagado
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'OFF')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='OFF', plazo_ms=1000)
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'TOGGLE')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='ON', plazo_ms=1000)


@pytest.mark.verifica('REQ-006')
def test_VER_006b(mqtt):
    """Verifica REQ-006."""
    # Estado previo: rele_encendido
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'ON')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='ON', plazo_ms=1000)
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'TOGGLE')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='OFF', plazo_ms=1000)


@pytest.mark.verifica('REQ-007')
def test_VER_007a(mqtt):
    """Verifica REQ-007."""
    # Estado previo: rele_apagado
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'OFF')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='OFF', plazo_ms=1000)
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', '1')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='ON', plazo_ms=1000)


@pytest.mark.verifica('REQ-007')
def test_VER_007b(mqtt):
    """Verifica REQ-007."""
    # Estado previo: rele_encendido
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'ON')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='ON', plazo_ms=1000)
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', '0')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='OFF', plazo_ms=1000)


@pytest.mark.verifica('REQ-008')
def test_VER_008(mqtt):
    """Verifica REQ-008."""
    # Estado previo: rele_apagado
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'OFF')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='OFF', plazo_ms=1000)
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'ON')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/RESULT', plazo_ms=1000)
    pasos.comparar_contenido(mqtt, 'stat/enchufe/RESULT', [{'campo': 'POWER', 'igual': 'ON'}])


@pytest.mark.verifica('REQ-009')
def test_VER_009(mqtt):
    """Verifica REQ-009."""
    # Estado previo: rele_encendido
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', 'ON')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='ON', plazo_ms=1000)
    pasos.publicar(mqtt, 'cmnd/enchufe/POWER', '')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/POWER', mensaje='ON', plazo_ms=1000)


@pytest.mark.verifica('REQ-010')
def test_VER_010(mqtt):
    """Verifica REQ-010."""
    pasos.publicar(mqtt, 'cmnd/enchufe/TelePeriod', '30')
    pasos.esperar_mensaje(mqtt, 'stat/enchufe/RESULT', plazo_ms=1000)
    pasos.comparar_contenido(mqtt, 'stat/enchufe/RESULT', [{'campo': 'TelePeriod', 'igual': 30}])
    pasos.periodicidad(mqtt, 'tele/enchufe/STATE', periodo_ms=30000, tolerancia_ms=3000, repeticiones=2)


@pytest.mark.verifica('REQ-011')
def test_VER_011(mqtt):
    """Verifica REQ-011."""
    pasos.esperar_mensaje(mqtt, 'tele/enchufe/STATE', plazo_ms=12000)
    pasos.comparar_contenido(mqtt, 'tele/enchufe/STATE', [{'campo': 'Time', 'formato': '^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}$'}, {'campo': 'Uptime', 'formato': '^\\d+T\\d{2}:\\d{2}:\\d{2}$'}, {'campo': 'UptimeSec', 'minimo': 0}, {'campo': 'POWER', 'uno_de': ['ON', 'OFF']}])


@pytest.mark.verifica('REQ-013')
def test_VER_013(mqtt):
    """Verifica REQ-013."""
    pasos.last_will(mqtt, 'enchufe', 'tele/enchufe/LWT', 'Offline', plazo_ms=5000)


@pytest.mark.verifica('REQ-018')
def test_VER_018(mqtt):
    """Verifica REQ-018."""
    pasos.publicar_no_permitido(mqtt, 'stat/enchufe/POWER', 'ON')
    pasos.publicar_no_permitido(mqtt, 'tele/enchufe/STATE', '{}')


@pytest.mark.verifica('REQ-020')
def test_VER_020(mqtt):
    """Verifica REQ-020."""
    pasos.conectar_sin_credenciales(mqtt)
