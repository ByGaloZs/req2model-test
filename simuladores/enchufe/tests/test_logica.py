"""Reglas del enchufe sin red: qué publica ante cada orden de ``cmnd/enchufe/POWER``."""

import pytest

from simulador import STAT_POWER, STAT_RESULT, Enchufe, Publicacion, leer_errores


def confirmacion(estado: str) -> tuple[Publicacion, ...]:
    return (Publicacion(STAT_RESULT, f'{{"POWER":"{estado}"}}'), Publicacion(STAT_POWER, estado))


@pytest.mark.parametrize(
    ("inicial", "orden", "final"),
    [
        (False, "ON", True), (True, "OFF", False), (False, "TOGGLE", True), (True, "TOGGLE", False),
        (False, "1", True), (True, "0", False), (False, "2", True),
        (False, "on", True), (True, "Off", False), (False, "toggle", True), (False, " ON ", True),
    ],
)
def test_ordenes_validas(inicial, orden, final):
    enchufe = Enchufe()
    enchufe.encendido = inicial
    respuesta = enchufe.orden_power(orden)
    assert enchufe.encendido is final
    assert respuesta.publicaciones == confirmacion("ON" if final else "OFF")
    assert respuesta.retardo == 0


@pytest.mark.parametrize("inicial", [False, True])
def test_consulta_vacia_no_cambia_el_estado(inicial):
    enchufe = Enchufe()
    enchufe.encendido = inicial
    respuesta = enchufe.orden_power("")
    assert enchufe.encendido is inicial
    assert respuesta.publicaciones == confirmacion("ON" if inicial else "OFF")


@pytest.mark.parametrize("orden", ["ENCIENDE", "3", "ONN", "{}"])
def test_orden_desconocida_se_ignora(orden):
    enchufe = Enchufe()
    enchufe.encendido = True
    assert enchufe.orden_power(orden).publicaciones == ()
    assert enchufe.encendido is True


def test_leer_errores():
    assert leer_errores(None) == frozenset()
    assert leer_errores("") == frozenset()
    assert leer_errores(" e01 ,") == {"E01"}
    with pytest.raises(ValueError, match="E99"):
        leer_errores("E01,E99")
