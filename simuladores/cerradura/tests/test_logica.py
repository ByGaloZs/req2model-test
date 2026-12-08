"""Reglas de la cerradura sin red: qué publica ante cada orden."""

import json

import pytest

from simulador import CODIGO, MOVIMIENTO, STATE, Cerradura, Publicacion, leer_errores


def orden(accion, codigo=CODIGO) -> str:
    datos = {"action": accion}
    if codigo is not None:
        datos["code"] = codigo
    return json.dumps(datos)


def estado(carga: str) -> Publicacion:
    return Publicacion(STATE, carga, retenido=True)


def test_arranca_bloqueada():
    assert Cerradura().estado == "LOCKED"


@pytest.mark.parametrize(
    ("accion", "intermedio", "final"), [("LOCK", "LOCKING", "LOCKED"), ("UNLOCK", "UNLOCKING", "UNLOCKED")]
)
def test_orden_valida(accion, intermedio, final):
    cerradura = Cerradura()
    movimiento = cerradura.orden(orden(accion))
    assert movimiento.intermedio == estado(intermedio)
    assert movimiento.final == estado(final)
    assert movimiento.retardo == MOVIMIENTO
    cerradura.completar(movimiento.final)
    assert cerradura.estado == final


@pytest.mark.parametrize(
    "carga",
    [
        orden("UNLOCK", None), orden("UNLOCK", "0000"), orden("UNLOCK", 1234), orden("LOCK", ""),
        orden("OPEN"), orden("lock"), orden(None), "UNLOCK", "", "[]", '{"action":"UNLOCK","code":"1234"',
    ],
)
def test_orden_ignorada(carga):
    cerradura = Cerradura()
    assert cerradura.orden(carga) is None
    assert cerradura.estado == "LOCKED"


def test_restablecer_vuelve_a_bloqueada():
    cerradura = Cerradura()
    cerradura.completar(cerradura.orden(orden("UNLOCK")).final)
    assert cerradura.restablecer() == estado("LOCKED")
    assert cerradura.estado == "LOCKED"


def test_leer_errores():
    assert leer_errores(None) == frozenset()
    assert leer_errores(" e01 , E06") == {"E01", "E06"}
    with pytest.raises(ValueError, match="E07"):
        leer_errores("E07")
