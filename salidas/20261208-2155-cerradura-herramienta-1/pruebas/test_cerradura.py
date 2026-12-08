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
    # Estado previo: desbloqueada
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"UNLOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='UNLOCKED', plazo_ms=2999)
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"LOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', plazo_ms=2999)
    pasos.comparar_contenido(mqtt, 'cerradura/state', [{'igual': 'LOCKED', 'formato': '^LOCKED$'}])


@pytest.mark.verifica('REQ-002')
def test_VER_002(mqtt):
    """Verifica REQ-002."""
    # Estado previo: bloqueada
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"LOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='LOCKED', plazo_ms=2999)
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"UNLOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', plazo_ms=2999)
    pasos.comparar_contenido(mqtt, 'cerradura/state', [{'igual': 'UNLOCKED', 'formato': '^UNLOCKED$'}])


@pytest.mark.verifica('REQ-003')
def test_VER_003(mqtt):
    """Verifica REQ-003."""
    # Estado previo: desbloqueada
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"UNLOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='UNLOCKED', plazo_ms=2999)
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"LOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', plazo_ms=2999)
    pasos.comparar_contenido(mqtt, 'cerradura/state', [{'igual': 'LOCKING', 'formato': '^LOCKING$'}])
    pasos.esperar_mensaje(mqtt, 'cerradura/state', plazo_ms=2999)
    pasos.comparar_contenido(mqtt, 'cerradura/state', [{'igual': 'LOCKED', 'formato': '^LOCKED$'}])


@pytest.mark.verifica('REQ-006')
def test_VER_006(mqtt):
    """Verifica REQ-006."""
    pasos.last_will(mqtt, 'cerradura', 'cerradura/availability', 'offline', plazo_ms=5000)


@pytest.mark.verifica('REQ-007')
def test_VER_007(mqtt):
    """Verifica REQ-007."""
    # Estado previo: bloqueada
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"LOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='LOCKED', plazo_ms=2999)
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"JAM","code":"1234"}')
    pasos.no_llega_mensaje(mqtt, 'cerradura/state', durante_ms=2000)
    pasos.no_llega_mensaje(mqtt, 'cerradura/availability', durante_ms=2000)


@pytest.mark.verifica('REQ-008')
def test_VER_008a(mqtt):
    """Verifica REQ-008."""
    # Estado previo: bloqueada
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"LOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='LOCKED', plazo_ms=2999)
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"UNLOCK"}')
    pasos.no_llega_mensaje(mqtt, 'cerradura/state', durante_ms=2000)
    pasos.no_llega_mensaje(mqtt, 'cerradura/availability', durante_ms=2000)


@pytest.mark.verifica('REQ-008')
def test_VER_008b(mqtt):
    """Verifica REQ-008."""
    # Estado previo: bloqueada
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"LOCK","code":"1234"}')
    pasos.esperar_mensaje(mqtt, 'cerradura/state', mensaje='LOCKED', plazo_ms=2999)
    pasos.publicar(mqtt, 'cerradura/set', '{"action":"UNLOCK","code":"0000"}')
    pasos.no_llega_mensaje(mqtt, 'cerradura/state', durante_ms=2000)
    pasos.no_llega_mensaje(mqtt, 'cerradura/availability', durante_ms=2000)


@pytest.mark.verifica('REQ-009')
def test_VER_009(mqtt):
    """Verifica REQ-009."""
    pasos.conectar_sin_credenciales(mqtt)


@pytest.mark.verifica('REQ-010')
def test_VER_010a(mqtt):
    """Verifica REQ-010."""
    pasos.publicar_no_permitido(mqtt, 'cerradura/state', 'LOCKED')


@pytest.mark.verifica('REQ-010')
def test_VER_010b(mqtt):
    """Verifica REQ-010."""
    pasos.publicar_no_permitido(mqtt, 'cerradura/availability', 'online')
