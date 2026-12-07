"""Requisito "Estado inicial de cada prueba" (cambio ``restablece-simulador``), sin red.

Las pruebas apuntan a un puerto donde no hay bróker: si la ejecución intenta restablecer el
simulador, no lo consigue y cada prueba cuenta como ``error``. Así se comprueba cuándo se
activa y que un fallo al restablecer no se confunde con una prueba que falla. El
restablecimiento real contra el bróker lo comprueban las pruebas del simulador y la
ejecución de las corridas guardadas.
"""

from pathlib import Path

import pytest
from datos_ejemplo import HERRAMIENTA, copiar_datos

from req2model.ejecucion.__main__ import main
from req2model.ejecucion.corridas import carpeta_de
from req2model.ejecucion.ejecutar import VARIABLE_RESTABLECER, ejecutar

SIN_BROKER = {"MQTT_HOST": "127.0.0.1", "MQTT_PUERTO": "9"}
DESACTIVADO = ["pasa", "pasa", "falla"]
SIN_RESTABLECER = ["error", "error", "error"]


@pytest.fixture
def raiz(tmp_path) -> Path:
    return copiar_datos(tmp_path)


@pytest.fixture(autouse=True)
def _sin_broker(monkeypatch):
    monkeypatch.delenv(VARIABLE_RESTABLECER, raising=False)
    for nombre, valor in SIN_BROKER.items():
        monkeypatch.setenv(nombre, valor)


def _resultados(ejecucion) -> list[str]:
    return [r["resultado"] for r in ejecucion.resultados]


def test_por_defecto_no_restablece(raiz):
    assert _resultados(ejecutar(carpeta_de(HERRAMIENTA, raiz))) == DESACTIVADO


def test_un_fallo_al_restablecer_es_error_y_no_falla(raiz):
    ejecucion = ejecutar(carpeta_de(HERRAMIENTA, raiz), restablecer=True)
    assert _resultados(ejecucion) == SIN_RESTABLECER
    assert "ConnectionRefusedError" in ejecucion.registro or "SimuladorNoRestablecido" in ejecucion.registro


def test_la_variable_de_entorno_lo_activa(raiz, monkeypatch):
    monkeypatch.setenv(VARIABLE_RESTABLECER, "1")
    assert _resultados(ejecutar(carpeta_de(HERRAMIENTA, raiz))) == SIN_RESTABLECER


def test_el_parametro_manda_sobre_la_variable(raiz, monkeypatch):
    monkeypatch.setenv(VARIABLE_RESTABLECER, "1")
    assert _resultados(ejecutar(carpeta_de(HERRAMIENTA, raiz), restablecer=False)) == DESACTIVADO


def test_la_orden_con_restablecer(raiz, capsys):
    assert main([HERRAMIENTA, "--raiz", str(raiz), "--restablecer"]) == 0
    assert "3 error" in capsys.readouterr().out
