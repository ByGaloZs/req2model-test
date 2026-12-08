"""Errores inyectados (``errores.md``): cada uno muestra su fallo y no cambia el resto.

Primero las reglas sin red (rápidas) y después, contra el bróker, una prueba por error
con el doble de las pruebas generadas (usuario ``pruebas``).
"""

import json
from datetime import datetime

import pytest

from simulador import STAT_POWER, STAT_RESULT, Enchufe, Publicacion

POWER, RESULT = "stat/enchufe/POWER", "stat/enchufe/RESULT"
STATE, LWT = "tele/enchufe/STATE", "tele/enchufe/LWT"
MARGEN = 1.0


def estado_tras(errores: str, inicial: bool, orden: str) -> bool:
    enchufe = Enchufe(frozenset({errores}) if errores else frozenset())
    enchufe.encendido = inicial
    enchufe.orden_power(orden)
    return enchufe.encendido


# --- Reglas sin red -------------------------------------------------------------

# (error, estado inicial, orden, estado final con el error, estado final correcto)
CAMBIOS_DE_ESTADO = [
    ("E02", True, "OFF", True, False),
    ("E03", True, "TOGGLE", True, False),
    ("E03", True, "2", True, False),
    ("E04", False, "1", False, True),
    ("E04", True, "0", True, False),
    ("E06", False, "", True, False),
    ("E06", True, "", False, True),
]


@pytest.mark.parametrize(("error", "inicial", "orden", "con_error", "correcto"), CAMBIOS_DE_ESTADO)
def test_logica_cada_error_cambia_su_orden(error, inicial, orden, con_error, correcto):
    assert estado_tras("", inicial, orden) is correcto
    assert estado_tras(error, inicial, orden) is con_error


# El resto de órdenes da el mismo estado que el simulador correcto.
RESTO = {
    "E02": ["ON", "0", "TOGGLE", "2", "1"],
    "E03": ["ON", "OFF", "1", "0"],
    "E04": ["ON", "OFF", "TOGGLE", "2"],
    "E06": ["ON", "OFF", "TOGGLE", "1", "0", "2"],
}


@pytest.mark.parametrize(("error", "orden"), [(e, o) for e, ordenes in RESTO.items() for o in ordenes])
@pytest.mark.parametrize("inicial", [False, True])
def test_logica_el_resto_de_ordenes_no_cambia(error, orden, inicial):
    assert estado_tras(error, inicial, orden) is estado_tras("", inicial, orden)


def test_logica_e04_no_responde_a_1_ni_0():
    enchufe = Enchufe(frozenset({"E04"}))
    assert enchufe.orden_power("1").publicaciones == ()
    assert enchufe.orden_power("0").publicaciones == ()


def test_logica_e05_quita_result_solo_en_potencia():
    enchufe = Enchufe(frozenset({"E05"}))
    assert enchufe.orden_power("ON").publicaciones == (Publicacion(STAT_POWER, "ON"),)
    assert enchufe.orden_power("").publicaciones == (Publicacion(STAT_POWER, "ON"),)
    assert enchufe.orden_teleperiod("30").publicaciones == (Publicacion(STAT_RESULT, '{"TelePeriod":30}'),)


def test_logica_e07_retiene_solo_stat_power():
    publicaciones = Enchufe(frozenset({"E07"})).orden_power("ON").publicaciones
    assert publicaciones == (
        Publicacion(STAT_RESULT, '{"POWER":"ON"}'),
        Publicacion(STAT_POWER, "ON", retenido=True),
    )


def test_logica_e08_confirma_el_periodo_pero_no_lo_aplica():
    enchufe = Enchufe(frozenset({"E08"}))
    respuesta = enchufe.orden_teleperiod("30")
    assert respuesta.publicaciones == (Publicacion(STAT_RESULT, '{"TelePeriod":30}'),)
    assert enchufe.teleperiod == 30 and enchufe.periodo_telemetria == 10
    correcto = Enchufe()
    correcto.orden_teleperiod("30")
    assert correcto.periodo_telemetria == 30


def test_logica_e09_quita_power_de_la_telemetria():
    ahora = datetime(2026, 12, 7, 10, 0, 0)
    correcto = json.loads(Enchufe().telemetria(ahora, 60).carga)
    con_error = json.loads(Enchufe(frozenset({"E09"})).telemetria(ahora, 60).carga)
    assert "POWER" not in con_error
    assert con_error == {k: v for k, v in correcto.items() if k != "POWER"}


# --- Contra el bróker ------------------------------------------------------------


@pytest.mark.broker
def test_e01_retrasa_la_confirmacion_dos_segundos(arrancar_simulador, pruebas):
    arrancar_simulador("E01")
    pruebas.suscribir(POWER)
    enviado = pruebas.publicar("cmnd/enchufe/POWER", "ON")
    assert pruebas.esperar(POWER, plazo=1) is None, "con E01 la confirmación no debe llegar antes de 1 s"
    estado = pruebas.esperar(POWER, "ON", plazo=3)
    assert estado, "con E01 la confirmación debe llegar"
    assert 1.8 <= estado[0] - enviado < 3


@pytest.mark.broker
def test_e01_no_cambia_la_consulta_ni_la_orden_desconocida(arrancar_simulador, pruebas):
    arrancar_simulador("E01")
    pruebas.suscribir(POWER)
    enviado = pruebas.publicar("cmnd/enchufe/POWER", "")
    estado = pruebas.esperar(POWER, "OFF", plazo=1)
    assert estado and estado[0] - enviado < 1, "la consulta no debe retrasarse"
    pruebas.publicar("cmnd/enchufe/POWER", "ENCIENDE")
    assert pruebas.esperar(POWER, plazo=3) is None


@pytest.mark.broker
def test_e02_off_no_apaga(arrancar_simulador, pruebas):
    arrancar_simulador("E02")
    pruebas.suscribir(POWER)
    pruebas.publicar("cmnd/enchufe/POWER", "ON")
    assert pruebas.esperar(POWER, "ON", plazo=1)
    pruebas.publicar("cmnd/enchufe/POWER", "OFF")
    estado = pruebas.esperar(POWER, plazo=1)
    assert estado and estado[1] == "ON", "con E02 la orden OFF debe dejar el enchufe encendido"
    pruebas.publicar("cmnd/enchufe/POWER", "0")
    assert pruebas.esperar(POWER, plazo=1)[1] == "OFF", "con E02 la carga 0 debe seguir apagando"


@pytest.mark.broker
def test_e03_toggle_no_apaga(arrancar_simulador, pruebas):
    arrancar_simulador("E03")
    pruebas.suscribir(POWER)
    pruebas.publicar("cmnd/enchufe/POWER", "TOGGLE")
    assert pruebas.esperar(POWER, plazo=1)[1] == "ON", "desde OFF, TOGGLE sigue encendiendo"
    pruebas.publicar("cmnd/enchufe/POWER", "TOGGLE")
    assert pruebas.esperar(POWER, plazo=1)[1] == "ON", "con E03 TOGGLE no debe apagar"
    pruebas.publicar("cmnd/enchufe/POWER", "OFF")
    assert pruebas.esperar(POWER, plazo=1)[1] == "OFF"


@pytest.mark.broker
def test_e04_ignora_1_y_0(arrancar_simulador, pruebas):
    arrancar_simulador("E04")
    pruebas.suscribir(POWER)
    pruebas.publicar("cmnd/enchufe/POWER", "1")
    assert pruebas.esperar(POWER, plazo=1) is None, "con E04 la carga 1 no debe responder"
    pruebas.publicar("cmnd/enchufe/POWER", "ON")
    assert pruebas.esperar(POWER, plazo=1)[1] == "ON"
    pruebas.publicar("cmnd/enchufe/POWER", "0")
    assert pruebas.esperar(POWER, plazo=1) is None, "con E04 la carga 0 no debe responder"
    pruebas.publicar("cmnd/enchufe/POWER", "2")
    assert pruebas.esperar(POWER, plazo=1)[1] == "OFF", "con E04 la carga 2 sigue conmutando"


@pytest.mark.broker
def test_e05_no_publica_result_tras_power(arrancar_simulador, pruebas):
    arrancar_simulador("E05")
    pruebas.suscribir(POWER, RESULT)
    pruebas.publicar("cmnd/enchufe/POWER", "ON")
    assert pruebas.esperar(POWER, "ON", plazo=1)
    assert pruebas.esperar(RESULT, plazo=1) is None, "con E05 no debe llegar RESULT tras POWER"
    pruebas.publicar("cmnd/enchufe/TelePeriod", "")
    resultado = pruebas.esperar(RESULT, plazo=1)
    assert resultado and json.loads(resultado[1]) == {"TelePeriod": 10}


@pytest.mark.broker
def test_e06_la_consulta_conmuta(arrancar_simulador, pruebas):
    arrancar_simulador("E06")
    pruebas.suscribir(POWER)
    pruebas.publicar("cmnd/enchufe/POWER", "")
    assert pruebas.esperar(POWER, plazo=1)[1] == "ON", "con E06 la consulta debe cambiar el estado"
    pruebas.publicar("cmnd/enchufe/POWER", "OFF")
    assert pruebas.esperar(POWER, plazo=1)[1] == "OFF"


@pytest.mark.broker
def test_e07_retiene_stat_power_y_el_correcto_lo_borra(arrancar_simulador, pruebas):
    simulador = arrancar_simulador("E07")
    pruebas.suscribir(POWER)
    pruebas.publicar("cmnd/enchufe/POWER", "ON")
    assert pruebas.esperar(POWER, "ON", plazo=1)
    pruebas.cliente.unsubscribe(POWER)
    pruebas.suscribir(POWER)
    retenido = pruebas.esperar(POWER, plazo=1)
    assert retenido and retenido[1:] == ("ON", True), "con E07 stat/enchufe/POWER debe quedar retenido"

    # El simulador correcto borra al arrancar lo que dejó E07, antes de darse por sano.
    simulador.parar()
    pruebas.cliente.unsubscribe(POWER)
    arrancar_simulador()
    pruebas.vaciar()
    pruebas.suscribir(POWER)
    assert pruebas.esperar(POWER, plazo=1) is None, "el simulador correcto no debe dejar POWER retenido"


@pytest.mark.broker
def test_e08_confirma_el_periodo_pero_no_lo_aplica(arrancar_simulador, pruebas):
    arrancar_simulador("E08")
    pruebas.suscribir(STATE, RESULT)
    pruebas.publicar("cmnd/enchufe/TelePeriod", "20")
    resultado = pruebas.esperar(RESULT, plazo=1)
    assert resultado and json.loads(resultado[1]) == {"TelePeriod": 20}
    pruebas.vaciar()
    primero = pruebas.esperar(STATE, plazo=10 + MARGEN)
    segundo = pruebas.esperar(STATE, plazo=10 + MARGEN)
    assert primero and segundo, "con E08 STATE debe seguir llegando cada 10 s"
    assert abs((segundo[0] - primero[0]) - 10) < MARGEN


@pytest.mark.broker
def test_e09_state_sin_power(arrancar_simulador, pruebas):
    pruebas.suscribir(STATE)
    arrancar_simulador("E09")
    mensaje = pruebas.esperar(STATE, plazo=10 + MARGEN)
    assert mensaje, "con E09 STATE debe seguir llegando"
    estado = json.loads(mensaje[1])
    assert "POWER" not in estado
    assert {"Time", "Uptime", "UptimeSec"} <= estado.keys()


@pytest.mark.broker
def test_e10_sin_ultima_voluntad(arrancar_simulador, pruebas):
    arrancar_simulador("E10")
    pruebas.suscribir(LWT)
    assert pruebas.esperar(LWT, "Online", plazo=1), "con E10 sigue publicando Online al conectar"
    pruebas.publicar("sim/enchufe/control", "desconectar")
    assert pruebas.esperar(LWT, "Offline", plazo=1.5) is None, "con E10 el bróker no debe publicar Offline"
    assert pruebas.esperar(LWT, "Online", plazo=5), "tras reconectarse vuelve a publicar Online"


@pytest.mark.broker
@pytest.mark.parametrize("error", [f"E{n:02d}" for n in range(1, 11)])
def test_restablecer_se_confirma_igual_con_cada_error(arrancar_simulador, pruebas, error):
    """La ejecución confirma ``restablecer`` con la consulta de TelePeriod: ningún error la cambia."""
    arrancar_simulador(error)
    pruebas.suscribir(RESULT)
    pruebas.publicar("cmnd/enchufe/TelePeriod", "30")
    assert pruebas.esperar(RESULT, '{"TelePeriod":30}', plazo=1)
    pruebas.publicar("sim/enchufe/control", "restablecer")
    pruebas.publicar("cmnd/enchufe/TelePeriod", "")
    assert pruebas.esperar(RESULT, '{"TelePeriod":10}', plazo=1), f"con {error} no se confirma restablecer"
