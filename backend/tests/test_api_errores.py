"""Escenarios del cambio ``errores-en-la-web``: detección por corrida, ejecución con error en la demo y turnos."""

import json
import shutil
import threading
import time
from pathlib import Path

import pytest
from datos_ejemplo import HERRAMIENTA, REFERENCIA, copiar_datos
from fastapi.testclient import TestClient

from req2model.api import corridas as api_corridas
from req2model.api import crear_app
from req2model.ejecucion import flujo as modulo_flujo

REPOSITORIO = Path(__file__).resolve().parents[2]
DEMO_H = f"demo-{HERRAMIENTA}"


@pytest.fixture(autouse=True)
def _sin_transformacion_ni_error_de_la_demo(monkeypatch):
    monkeypatch.setattr(modulo_flujo, "hay_transformacion", lambda: False)
    monkeypatch.delenv("REQ2MODEL_DEMO_ERROR", raising=False)
    monkeypatch.delenv("REQ2MODEL_DEMO_MQTT_HOST", raising=False)


@pytest.fixture
def raiz(tmp_path) -> Path:
    raiz = copiar_datos(tmp_path)
    (raiz / "simuladores" / "enchufe").mkdir(parents=True)
    shutil.copy(REPOSITORIO / "simuladores" / "enchufe" / "errores.md", raiz / "simuladores" / "enchufe")
    shutil.copytree(raiz / "salidas" / HERRAMIENTA, raiz / "demo" / HERRAMIENTA)
    return raiz


@pytest.fixture
def cliente(raiz) -> TestClient:
    return TestClient(crear_app(raiz))


@pytest.fixture
def con_error_de_la_demo(monkeypatch):
    monkeypatch.setenv("REQ2MODEL_DEMO_ERROR", "E03")
    monkeypatch.setenv("REQ2MODEL_DEMO_MQTT_HOST", "broker-con-error")


def resultados(carpeta: Path, variante: str, **pruebas: str) -> None:
    (carpeta / "resultados").mkdir(exist_ok=True)
    filas = [{"prueba": p, "verifica": "REQ-006", "resultado": r} for p, r in pruebas.items()]
    (carpeta / "resultados" / f"{variante}.json").write_text(json.dumps(filas), encoding="utf-8")


# --- Requirement: Detección de errores de una corrida ------------------------


def test_deteccion_con_la_regla_de_la_evaluacion(cliente, raiz):
    carpeta = raiz / "salidas" / HERRAMIENTA
    resultados(carpeta, "correcto", test_VER_006="pasa", test_ya_fallaba="falla")
    resultados(carpeta, "E03", test_VER_006="falla", test_ya_fallaba="falla")
    resultados(carpeta, "E02", test_VER_006="pasa", test_ya_fallaba="falla")
    deteccion = cliente.get(f"/api/corridas/{HERRAMIENTA}/errores").json()
    por_id = {e["id"]: e for e in deteccion["errores"]}
    assert [e["id"] for e in deteccion["errores"]] == [f"E{n:02d}" for n in range(1, 11)]
    assert (por_id["E03"]["estado"], por_id["E03"]["pruebas"]) == ("detectado", ["test_VER_006"])
    assert "REQ-006" in por_id["E03"]["requisito"]
    # La única prueba que falla con E02 ya fallaba con el enchufe correcto: no cuenta.
    assert (por_id["E02"]["estado"], por_id["E02"]["pruebas"]) == ("no_detectado", [])
    assert por_id["E01"]["estado"] == "sin_ejecutar"
    assert (deteccion["ejecutados"], deteccion["detectados"]) == (2, 1)


def test_sin_resultados_contra_el_enchufe_correcto_no_hay_deteccion(cliente, raiz):
    resultados(raiz / "salidas" / HERRAMIENTA, "E03", test_VER_006="falla")
    deteccion = cliente.get(f"/api/corridas/{HERRAMIENTA}/errores").json()
    assert {e["estado"] for e in deteccion["errores"]} == {"sin_ejecutar"}


def test_sin_catalogo_de_errores(cliente, raiz):
    shutil.rmtree(raiz / "simuladores")
    assert cliente.get(f"/api/corridas/{REFERENCIA}/errores").json() == {"errores": [], "ejecutados": 0, "detectados": 0}


def test_errores_de_una_corrida_inexistente(cliente):
    assert cliente.get("/api/corridas/no-existe/errores").status_code == 404


# --- Requirement: Ejecutar la demo con un error ------------------------------


def test_las_corridas_de_salidas_no_se_ejecutan_con_error(cliente, raiz, con_error_de_la_demo):
    resultados(raiz / "salidas" / HERRAMIENTA, "correcto", test_VER_006="pasa")
    respuesta = cliente.post(f"/api/corridas/{HERRAMIENTA}/ejecutar", params={"variante": "E03"})
    assert respuesta.status_code == 409
    assert "req2model.evaluacion" in respuesta.json()["detail"]
    assert not (raiz / "salidas" / HERRAMIENTA / "resultados" / "E03.json").exists()


def test_antes_hay_que_probar_con_el_enchufe_correcto(cliente, con_error_de_la_demo):
    respuesta = cliente.post(f"/api/corridas/{DEMO_H}/ejecutar", params={"variante": "E03"})
    assert respuesta.status_code == 409
    assert "enchufe correcto" in respuesta.json()["detail"]


def test_solo_el_error_de_la_demo(cliente, raiz, con_error_de_la_demo):
    resultados(raiz / "demo" / HERRAMIENTA, "correcto", test_VER_006="pasa")
    respuesta = cliente.post(f"/api/corridas/{DEMO_H}/ejecutar", params={"variante": "E01"})
    assert respuesta.status_code == 409
    assert "E03" in respuesta.json()["detail"]


def test_sin_enchufe_con_error(cliente, raiz):
    resultados(raiz / "demo" / HERRAMIENTA, "correcto", test_VER_006="pasa")
    respuesta = cliente.post(f"/api/corridas/{DEMO_H}/ejecutar", params={"variante": "E03"})
    assert respuesta.status_code == 409
    assert cliente.get("/api/demo").json()["enchufe_con_error"] is None


def test_ejecuta_contra_el_enchufe_con_error_y_la_demo_lo_cuenta(cliente, raiz, con_error_de_la_demo, monkeypatch):
    carpeta = raiz / "demo" / HERRAMIENTA
    resultados(carpeta, "correcto", test_VER_006="pasa")
    llamadas = []

    def ejecutar_pruebas(carpeta, variante, entorno=None):
        llamadas.append((carpeta, variante, entorno))
        resultados(carpeta, variante, test_VER_006="falla")

    monkeypatch.setattr(api_corridas, "ejecutar_pruebas", ejecutar_pruebas)
    demo = cliente.get("/api/demo").json()
    assert demo["enchufe_con_error"]["id"] == "E03" and "REQ-006" in demo["enchufe_con_error"]["requisito"]
    assert demo["corridas"][0]["con_error"] == "sin_ejecutar"
    assert cliente.get(f"/api/corridas/{DEMO_H}/estado", params={"variante": "E03"}).json()["estado"] == "sin_ejecutar"

    respuesta = cliente.post(f"/api/corridas/{DEMO_H}/ejecutar", params={"variante": "E03"})
    assert respuesta.status_code == 202
    assert (respuesta.json()["variante"], respuesta.json()["paso"]) == ("E03", "ejecucion")
    estado = cliente.get(f"/api/corridas/{DEMO_H}/estado", params={"variante": "E03"}).json()
    assert estado["estado"] == "terminado", estado
    assert llamadas == [(carpeta, "E03", {"MQTT_HOST": "broker-con-error"})]
    assert cliente.get("/api/demo").json()["corridas"][0]["con_error"] == "detectado"
    # El estado contra el enchufe correcto no cambia.
    assert cliente.get(f"/api/corridas/{DEMO_H}/estado").json()["variante"] == "correcto"


def test_no_se_reinicia_con_una_ejecucion_con_error_en_curso(cliente, raiz, con_error_de_la_demo):
    cliente.app.state.flujos.reservar(DEMO_H, "E03")
    assert cliente.post("/api/demo/reiniciar").status_code == 409


# --- Requirement: Un simulador, una ejecución --------------------------------


def test_la_segunda_corrida_espera_su_turno(raiz, monkeypatch):
    flujos = api_corridas.Flujos(raiz)
    monkeypatch.setattr(api_corridas, "flujo", lambda carpeta, raiz, al_empezar: al_empezar("ejecucion"))
    ocupado = flujos._simulador("correcto")
    ocupado.acquire()
    assert flujos.reservar(REFERENCIA)
    hilo = threading.Thread(target=flujos.ejecutar, args=(REFERENCIA,))
    hilo.start()
    for _ in range(100):
        if flujos.estado(REFERENCIA).paso == "espera":
            break
        time.sleep(0.01)
    assert (flujos.estado(REFERENCIA).estado, flujos.estado(REFERENCIA).paso) == ("en_curso", "espera")
    ocupado.release()
    hilo.join(timeout=5)
    assert flujos.estado(REFERENCIA).estado == "terminado"


def test_el_enchufe_con_error_tiene_su_propio_turno(raiz):
    flujos = api_corridas.Flujos(raiz)
    assert flujos._simulador("correcto") is not flujos._simulador("E03")
