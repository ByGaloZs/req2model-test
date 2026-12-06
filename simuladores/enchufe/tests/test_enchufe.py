"""Simulador correcto contra el bróker del Compose, con el doble de las pruebas generadas.

    docker compose up --build --wait broker
    pytest -m broker
"""

import json

import pytest

pytestmark = pytest.mark.broker

POWER, RESULT, LWT = "stat/enchufe/POWER", "stat/enchufe/RESULT", "tele/enchufe/LWT"


def test_orden_on_confirma_en_menos_de_un_segundo(arrancar_simulador, pruebas):
    arrancar_simulador()
    pruebas.suscribir(POWER, RESULT)
    enviado = pruebas.publicar("cmnd/enchufe/POWER", "ON")
    resultado = pruebas.esperar(RESULT, plazo=1)
    estado = pruebas.esperar(POWER, plazo=1)
    assert resultado and json.loads(resultado[1]) == {"POWER": "ON"}
    assert estado and estado[1] == "ON"
    assert estado[0] - enviado < 1


@pytest.mark.parametrize(
    ("orden", "esperado"),
    [("ON", "ON"), ("OFF", "OFF"), ("TOGGLE", "ON"), ("1", "ON"), ("0", "OFF"), ("2", "ON"), ("on", "ON")],
)
def test_cargas_del_contrato(arrancar_simulador, pruebas, orden, esperado):
    arrancar_simulador()  # arranca apagado
    pruebas.suscribir(POWER)
    pruebas.publicar("cmnd/enchufe/POWER", orden)
    assert pruebas.esperar(POWER, esperado), f"{orden} no dejó el enchufe en {esperado}"


def test_consulta_vacia_informa_sin_cambiar(arrancar_simulador, pruebas):
    arrancar_simulador()
    pruebas.suscribir(POWER)
    pruebas.publicar("cmnd/enchufe/POWER", "ON")
    assert pruebas.esperar(POWER, "ON")
    pruebas.publicar("cmnd/enchufe/POWER", "")
    assert pruebas.esperar(POWER, "ON")
    pruebas.publicar("cmnd/enchufe/POWER", "")
    assert pruebas.esperar(POWER, "ON"), "la consulta cambió el estado"


def test_orden_desconocida_no_publica_ni_cambia(arrancar_simulador, pruebas):
    arrancar_simulador()
    pruebas.suscribir(POWER)
    pruebas.publicar("cmnd/enchufe/POWER", "ENCIENDE")
    assert pruebas.esperar(POWER, plazo=1) is None, "se publicó estado ante una orden desconocida"
    pruebas.publicar("cmnd/enchufe/POWER", "")
    assert pruebas.esperar(POWER, "OFF")


def test_lwt_online_retenido_al_conectar(arrancar_simulador, pruebas):
    arrancar_simulador()
    pruebas.suscribir(LWT)
    mensaje = pruebas.esperar(LWT, "Online")
    assert mensaje, "no llegó Online en tele/enchufe/LWT"
    assert mensaje[2], "Online debe estar retenido"


def test_lwt_offline_al_perder_la_conexion(arrancar_simulador, pruebas):
    simulador = arrancar_simulador()
    pruebas.suscribir(LWT)
    assert pruebas.esperar(LWT, "Online")
    simulador.matar()
    assert pruebas.esperar(LWT, "Offline"), "el bróker no publicó la última voluntad"
