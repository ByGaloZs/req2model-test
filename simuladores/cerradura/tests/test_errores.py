"""Errores inyectados (``errores.md``): cada uno muestra su fallo y no cambia el resto."""

import json

import pytest

from simulador import Cerradura

SET, STATE, AVAILABILITY = "cerradura/set", "cerradura/state", "cerradura/availability"


def orden(accion: str, codigo: str | None = "1234") -> str:
    return json.dumps({"action": accion, "code": codigo} if codigo is not None else {"action": accion})


# --- Reglas sin red -------------------------------------------------------------


def test_logica_e01_solo_retrasa_lock():
    cerradura = Cerradura(frozenset({"E01"}))
    assert cerradura.orden(orden("LOCK")).retardo == 4.0
    assert cerradura.orden(orden("UNLOCK")).retardo == 1.0


def test_logica_e02_unlock_sin_codigo_correcto():
    cerradura = Cerradura(frozenset({"E02"}))
    assert cerradura.orden(orden("UNLOCK", "0000")) is not None
    assert cerradura.orden(orden("UNLOCK", None)) is not None
    assert cerradura.orden(orden("LOCK", "0000")) is None, "LOCK sigue exigiendo el código"


def test_logica_e03_estado_no_retenido():
    movimiento = Cerradura(frozenset({"E03"})).orden(orden("UNLOCK"))
    assert not movimiento.intermedio.retenido and not movimiento.final.retenido


def test_logica_e05_sin_intermedio():
    movimiento = Cerradura(frozenset({"E05"})).orden(orden("LOCK"))
    assert movimiento.intermedio is None and movimiento.final.carga == "LOCKED"


def test_logica_e06_accion_desconocida_desbloquea():
    cerradura = Cerradura(frozenset({"E06"}))
    assert cerradura.orden(orden("OPEN")).final.carga == "UNLOCKED"
    assert cerradura.orden(orden("OPEN", "0000")) is None, "sigue exigiendo el código"
    assert cerradura.orden(orden("LOCK")).final.carga == "LOCKED"


# --- Contra el bróker ------------------------------------------------------------


@pytest.mark.broker
def test_e01_lock_tarda_cuatro_segundos(arrancar_simulador, pruebas):
    arrancar_simulador("E01")
    pruebas.suscribir(STATE)
    pruebas.publicar(SET, orden("UNLOCK"))
    assert pruebas.esperar(STATE, "UNLOCKED", plazo=3), "UNLOCK no cambia con E01"
    enviado = pruebas.publicar(SET, orden("LOCK"))
    assert pruebas.esperar(STATE, "LOCKING", plazo=1)
    assert pruebas.esperar(STATE, "LOCKED", plazo=2.5) is None, "con E01 LOCKED no llega antes de 3 s"
    bloqueada = pruebas.esperar(STATE, "LOCKED", plazo=3)
    assert bloqueada and 3.5 <= bloqueada[0] - enviado < 5


@pytest.mark.broker
def test_e02_unlock_con_codigo_incorrecto(arrancar_simulador, pruebas):
    arrancar_simulador("E02")
    pruebas.suscribir(STATE)
    pruebas.publicar(SET, orden("UNLOCK", "0000"))
    assert pruebas.esperar(STATE, "UNLOCKED", plazo=3), "con E02 UNLOCK con código incorrecto desbloquea"
    pruebas.publicar(SET, orden("LOCK", "0000"))
    assert pruebas.esperar(STATE, plazo=2) is None, "LOCK con código incorrecto se sigue ignorando"


@pytest.mark.broker
def test_e03_estado_no_retenido(arrancar_simulador, pruebas):
    arrancar_simulador("E03")
    pruebas.suscribir(STATE)
    assert pruebas.esperar(STATE, plazo=1) is None, "con E03 no hay estado retenido al suscribirse"
    pruebas.publicar(SET, orden("UNLOCK"))
    assert pruebas.esperar(STATE, "UNLOCKED", plazo=3)
    pruebas.cliente.unsubscribe(STATE)
    pruebas.suscribir(STATE)
    assert pruebas.esperar(STATE, plazo=1) is None


@pytest.mark.broker
def test_e03_no_deja_rastro_para_el_correcto(arrancar_simulador, pruebas):
    simulador = arrancar_simulador()
    simulador.parar()
    arrancar_simulador("E03").parar()
    arrancar_simulador()
    pruebas.suscribir(STATE)
    retenido = pruebas.esperar(STATE, plazo=1)
    assert retenido and retenido[1:] == ("LOCKED", True)


@pytest.mark.broker
def test_e04_sin_ultima_voluntad(arrancar_simulador, pruebas):
    arrancar_simulador("E04")
    pruebas.suscribir(AVAILABILITY)
    assert pruebas.esperar(AVAILABILITY, "online", plazo=1)
    pruebas.publicar("sim/cerradura/control", "desconectar")
    assert pruebas.esperar(AVAILABILITY, "offline", plazo=1.5) is None, "con E04 no llega offline"
    assert pruebas.esperar(AVAILABILITY, "online", plazo=5)


@pytest.mark.broker
def test_e05_sin_estado_intermedio(arrancar_simulador, pruebas):
    arrancar_simulador("E05")
    pruebas.suscribir(STATE)
    pruebas.esperar(STATE, "LOCKED", plazo=1)
    pruebas.publicar(SET, orden("UNLOCK"))
    primero = pruebas.esperar(STATE, plazo=3)
    assert primero and primero[1] == "UNLOCKED", "con E05 el primer estado es ya el final"


@pytest.mark.broker
def test_e06_accion_desconocida_desbloquea(arrancar_simulador, pruebas):
    arrancar_simulador("E06")
    pruebas.suscribir(STATE)
    pruebas.esperar(STATE, "LOCKED", plazo=1)
    pruebas.publicar(SET, orden("OPEN"))
    assert pruebas.esperar(STATE, "UNLOCKED", plazo=3), "con E06 una acción desconocida desbloquea"
    pruebas.publicar(SET, orden("LOCK"))
    assert pruebas.esperar(STATE, "LOCKED", plazo=3)
