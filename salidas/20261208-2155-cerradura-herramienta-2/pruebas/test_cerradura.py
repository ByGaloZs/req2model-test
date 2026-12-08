"""Pruebas generadas automáticamente para Cerradura inteligente (cerradura)."""

import pytest

from req2model.transformacion import pasos


@pytest.fixture
def mqtt():
    with pasos.abrir_sesion(('cerradura/state', 'cerradura/availability')) as sesion:
        yield sesion


@pytest.mark.verifica('REQ-001')
def test_VER_001(mqtt):
    """Verifica REQ-001."""
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"LOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='LOCKED', plazo_ms=2999)


@pytest.mark.verifica('REQ-002')
def test_VER_002(mqtt):
    """Verifica REQ-002."""
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"UNLOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='UNLOCKED', plazo_ms=2999)


@pytest.mark.verifica('REQ-003')
def test_VER_003(mqtt):
    """Verifica REQ-003."""
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"LOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='LOCKING', plazo_ms=2000)
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='LOCKED', plazo_ms=2000)
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"UNLOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='UNLOCKING', plazo_ms=2000)
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='UNLOCKED', plazo_ms=2000)


@pytest.mark.verifica('REQ-006')
def test_VER_004(mqtt):
    """Verifica REQ-006."""
    pasos.last_will(mqtt, 'cerradura', 'cerradura/availability', 'offline', plazo_ms=10000)


@pytest.mark.verifica('REQ-007')
def test_VER_005(mqtt):
    """Verifica REQ-007."""
    # Estado previo: bloqueado
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"LOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='LOCKED', plazo_ms=2999)
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"OPEN","code":"1234"}')
    pasos.no_llega_mensaje(mqtt, 'cerradura/state', durante_ms=2000)
    pasos.no_llega_mensaje(mqtt, 'cerradura/availability', durante_ms=2000)


@pytest.mark.verifica('REQ-008')
def test_VER_006(mqtt):
    """Verifica REQ-008."""
    # Estado previo: bloqueado
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"LOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='LOCKED', plazo_ms=2999)
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"UNLOCK"}')
    pasos.no_llega_mensaje(mqtt, 'cerradura/state', durante_ms=2000)
    pasos.no_llega_mensaje(mqtt, 'cerradura/availability', durante_ms=2000)
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"UNLOCK","code":"9999"}')
    pasos.no_llega_mensaje(mqtt, 'cerradura/state', durante_ms=2000)
    pasos.no_llega_mensaje(mqtt, 'cerradura/availability', durante_ms=2000)


@pytest.mark.verifica('REQ-009')
def test_VER_007(mqtt):
    """Verifica REQ-009."""
    pasos.conectar_sin_credenciales(mqtt)


@pytest.mark.verifica('REQ-010')
def test_VER_008(mqtt):
    """Verifica REQ-010."""
    pasos.publicar_no_permitido(mqtt, 'cerradura/state', 'LOCKED')
    pasos.publicar_no_permitido(mqtt, 'cerradura/availability', 'online')
