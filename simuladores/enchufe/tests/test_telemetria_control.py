"""TelePeriod, telemetría en ``tele/enchufe/STATE`` y control del banco de pruebas (tarea 3.2).

Contra el bróker del Compose, con el doble de las pruebas generadas (usuario ``pruebas``).
Estas pruebas esperan periodos reales de telemetría, así que tardan unos segundos cada una.
"""

import json
import re

import pytest

pytestmark = pytest.mark.broker

STATE, RESULT, LWT, POWER = "tele/enchufe/STATE", "stat/enchufe/RESULT", "tele/enchufe/LWT", "stat/enchufe/POWER"
MARGEN = 1.0


def dos_mensajes_state(pruebas, periodo):
    primero = pruebas.esperar(STATE, plazo=periodo + MARGEN)
    assert primero, f"no llegó tele/enchufe/STATE en {periodo + MARGEN} s"
    segundo = pruebas.esperar(STATE, plazo=periodo + MARGEN)
    assert segundo, "no llegó el segundo tele/enchufe/STATE"
    return primero, segundo


def test_telemetria_cada_10_segundos_por_defecto(arrancar_simulador, pruebas):
    pruebas.suscribir(STATE)
    arrancar_simulador()
    primero, segundo = dos_mensajes_state(pruebas, 10)
    assert abs((segundo[0] - primero[0]) - 10) < MARGEN
    estado = json.loads(segundo[1])
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", estado["Time"])
    assert re.fullmatch(r"\d+T\d{2}:\d{2}:\d{2}", estado["Uptime"])
    assert isinstance(estado["UptimeSec"], int) and estado["UptimeSec"] >= 10
    assert estado["POWER"] == "OFF"
    pruebas.cliente.unsubscribe(STATE)
    pruebas.suscribir(STATE)
    assert pruebas.esperar(STATE, plazo=1) is None, "tele/enchufe/STATE no debe quedar retenido"


def test_telemetria_refleja_el_estado(arrancar_simulador, pruebas):
    arrancar_simulador()
    pruebas.suscribir(STATE, POWER)
    pruebas.publicar("cmnd/enchufe/POWER", "ON")
    assert pruebas.esperar(POWER, "ON")
    mensaje = pruebas.esperar(STATE, plazo=10 + MARGEN)
    assert mensaje and json.loads(mensaje[1])["POWER"] == "ON"


def test_cambio_de_periodo(arrancar_simulador, pruebas):
    arrancar_simulador()
    pruebas.suscribir(STATE, RESULT)
    enviado = pruebas.publicar("cmnd/enchufe/TelePeriod", "12")
    resultado = pruebas.esperar(RESULT, plazo=1)
    assert resultado and json.loads(resultado[1]) == {"TelePeriod": 12}
    pruebas.vaciar()
    primero, segundo = dos_mensajes_state(pruebas, 12)
    assert abs((primero[0] - enviado) - 12) < MARGEN, "el periodo nuevo debe contar desde la orden"
    assert abs((segundo[0] - primero[0]) - 12) < MARGEN


@pytest.mark.parametrize("carga", ["5", "3601", "abc"])
def test_periodo_no_valido_se_ignora(arrancar_simulador, pruebas, carga):
    arrancar_simulador()
    pruebas.suscribir(RESULT)
    pruebas.publicar("cmnd/enchufe/TelePeriod", carga)
    assert pruebas.esperar(RESULT, plazo=1) is None, f"{carga!r} no debe confirmarse"
    pruebas.publicar("cmnd/enchufe/TelePeriod", "")
    consulta = pruebas.esperar(RESULT)
    assert consulta and json.loads(consulta[1]) == {"TelePeriod": 10}


def test_control_desconectar_publica_offline_y_vuelve_online(arrancar_simulador, pruebas):
    arrancar_simulador()
    pruebas.suscribir(LWT, POWER)
    assert pruebas.esperar(LWT, "Online")
    pruebas.publicar("sim/enchufe/control", "desconectar")
    offline = pruebas.esperar(LWT, "Offline")
    assert offline, "no llegó Offline tras desconectar"
    online = pruebas.esperar(LWT, "Online", plazo=6)
    assert online, "el simulador no volvió a conectarse"
    assert 1.5 <= online[0] - offline[0] < 5, "la reconexión debe llegar a los 2 segundos"
    pruebas.publicar("cmnd/enchufe/POWER", "ON")
    assert pruebas.esperar(POWER, "ON"), "tras reconectarse debe seguir atendiendo órdenes"


def test_control_ignora_otras_cargas(arrancar_simulador, pruebas):
    arrancar_simulador()
    pruebas.suscribir(LWT)
    assert pruebas.esperar(LWT, "Online")
    pruebas.publicar("sim/enchufe/control", "reiniciar")
    assert pruebas.esperar(LWT, "Offline", plazo=2) is None


def test_control_restablecer_vuelve_al_estado_de_arranque(arrancar_simulador, pruebas):
    """Escenario "Restablecer después de cambiar el estado" (cambio restablece-simulador)."""
    arrancar_simulador()
    pruebas.suscribir(STATE, RESULT, POWER, LWT)
    assert pruebas.esperar(LWT, "Online")
    pruebas.publicar("cmnd/enchufe/POWER", "ON")
    assert pruebas.esperar(POWER, "ON")
    pruebas.publicar("cmnd/enchufe/TelePeriod", "30")
    assert pruebas.esperar(RESULT, '{"TelePeriod":30}')
    pruebas.vaciar()
    enviado = pruebas.publicar("sim/enchufe/control", "restablecer")
    pruebas.publicar("cmnd/enchufe/POWER", "")
    consulta = pruebas.esperar(POWER)
    assert consulta and consulta[1] == "OFF"
    pruebas.publicar("cmnd/enchufe/TelePeriod", "")
    assert pruebas.esperar(RESULT, '{"TelePeriod":10}')
    assert pruebas.esperar(LWT, "Offline", plazo=0.5) is None, "restablecer no debe desconectar"
    state = pruebas.esperar(STATE, plazo=10 + MARGEN)
    assert state, "no llegó tele/enchufe/STATE tras restablecer"
    assert abs((state[0] - enviado) - 10) < MARGEN, "el periodo debe contar desde restablecer"
    assert json.loads(state[1])["POWER"] == "OFF"
