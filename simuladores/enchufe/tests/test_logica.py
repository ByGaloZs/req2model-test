"""Reglas del enchufe sin red: qué publica ante cada orden y en la telemetría."""

import json
from datetime import datetime

import pytest

from simulador import STAT_POWER, STAT_RESULT, TELE_STATE, Enchufe, Publicacion, leer_errores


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
    assert leer_errores("E02,e10") == {"E02", "E10"}
    with pytest.raises(ValueError, match="E99"):
        leer_errores("E01,E99")
    with pytest.raises(ValueError, match="E11"):
        leer_errores("E11")


# --- TelePeriod y telemetría (tarea 3.2) ---------------------------------------


@pytest.mark.parametrize(("carga", "periodo"), [("30", 30), ("10", 10), ("3600", 3600), (" 45 ", 45)])
def test_teleperiod_valido(carga, periodo):
    enchufe = Enchufe()
    respuesta = enchufe.orden_teleperiod(carga)
    assert enchufe.teleperiod == periodo
    assert respuesta.publicaciones == (Publicacion(STAT_RESULT, f'{{"TelePeriod":{periodo}}}'),)


@pytest.mark.parametrize("carga", ["5", "9", "3601", "0", "1", "abc", "30.5", "-30", "1e2"])
def test_teleperiod_no_valido_se_ignora(carga):
    enchufe = Enchufe()
    assert enchufe.orden_teleperiod(carga).publicaciones == ()
    assert enchufe.teleperiod == 10


def test_teleperiod_vacio_consulta():
    enchufe = Enchufe()
    enchufe.orden_teleperiod("60")
    assert enchufe.orden_teleperiod("").publicaciones == (Publicacion(STAT_RESULT, '{"TelePeriod":60}'),)
    assert enchufe.teleperiod == 60


@pytest.mark.parametrize(
    ("segundos", "uptime"), [(0, "0T00:00:00"), (60, "0T00:01:00"), (3661, "0T01:01:01"), (90061, "1T01:01:01")]
)
def test_telemetria(segundos, uptime):
    enchufe = Enchufe()
    enchufe.encendido = True
    publicacion = enchufe.telemetria(datetime(2026, 12, 7, 10, 0, 5), segundos)
    assert publicacion.tema == TELE_STATE
    assert not publicacion.retenido
    assert json.loads(publicacion.carga) == {
        "Time": "2026-12-07T10:00:05", "Uptime": uptime, "UptimeSec": segundos, "POWER": "ON",
    }


def test_restablecer_vuelve_al_estado_de_arranque():
    enchufe = Enchufe(leer_errores("E01"))
    enchufe.orden_power("ON")
    enchufe.orden_teleperiod("30")
    enchufe.restablecer()
    assert enchufe.estado == "OFF"
    assert enchufe.teleperiod == 10
    assert enchufe.periodo_telemetria == 10, "la telemetría también vuelve a publicarse cada 10 s"
    assert enchufe.errores == frozenset({"E01"}), "restablecer no cambia los errores inyectados"
