"""Escenarios añadidos a la spec ``api-backend`` por el cambio ``informe-web``."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest
from datos_ejemplo import HERRAMIENTA, REFERENCIA, copiar_datos
from fastapi.testclient import TestClient

from req2model.api import crear_app
from req2model.ejecucion import flujo as modulo_flujo
from req2model.ejecucion.__main__ import main as orden_ejecucion
from req2model.ejecucion.corridas import carpeta_de
from req2model.ejecucion.flujo import ErrorDeTransformacion, flujo, transformar


@pytest.fixture(autouse=True)
def _sin_transformacion_en_doble(monkeypatch):
    monkeypatch.setattr(modulo_flujo, "hay_transformacion", lambda: False)


@pytest.fixture
def raiz(tmp_path) -> Path:
    return copiar_datos(tmp_path)


@pytest.fixture
def cliente(raiz) -> TestClient:
    return TestClient(crear_app(raiz))


# --- Requirement: Dispositivos de entrada ------------------------------------


def test_dispositivos_de_entrada(cliente):
    respuesta = cliente.get("/api/dispositivos")
    assert respuesta.status_code == 200
    assert respuesta.json() == [{"dispositivo": "enchufe", "requisitos": 4}]


# --- Requirement: Consulta de corridas ---------------------------------------


def test_lista_de_corridas(cliente):
    respuesta = cliente.get("/api/corridas")
    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {
            "corrida": HERRAMIENTA,
            "dispositivo": "enchufe",
            "rama": "herramienta",
            "fecha": "2026-12-06T10:30:00+01:00",
            "tiene_informe": False,
        },
        {
            "corrida": REFERENCIA,
            "dispositivo": "enchufe",
            "rama": "referencia",
            "fecha": "2026-12-06T10:35:00+01:00",
            "tiene_informe": False,
        },
    ]


def test_detalle_de_una_corrida_de_la_herramienta(cliente):
    cuerpo = cliente.get(f"/api/corridas/{HERRAMIENTA}").json()
    assert cuerpo["meta"]["corrida"] == HERRAMIENTA and cuerpo["meta"]["intentos"] == 2
    assert cuerpo["tiene_informe"] is False
    assert [r["id"] for r in cuerpo["requisitos"]] == ["REQ-001", "REQ-002", "REQ-003", "REQ-004"]
    assert [i["intento"] for i in cuerpo["validacion"]] == [1, 2]
    assert cuerpo["validacion"][0]["errores"][0]["codigo"] == "tema_no_declarado"
    assert "verification def VER_001" in cuerpo["modelo"]
    assert [p["archivo"] for p in cuerpo["pruebas"]] == ["test_enchufe.py"]
    assert "def test_VER_001(" in cuerpo["pruebas"][0]["contenido"]


def test_detalle_de_una_corrida_de_la_referencia(cliente):
    cuerpo = cliente.get(f"/api/corridas/{REFERENCIA}").json()
    assert cuerpo["meta"]["rama"] == "referencia"
    assert cuerpo["validacion"] is None
    assert "verification def VerificarEncendido" in cuerpo["modelo"]


def test_detalle_de_una_corrida_sin_transformar(cliente, raiz):
    carpeta = carpeta_de(HERRAMIENTA, raiz)
    (carpeta / "modelo.sysml").unlink()
    (carpeta / "pruebas" / "test_enchufe.py").unlink()
    cuerpo = cliente.get(f"/api/corridas/{HERRAMIENTA}").json()
    assert cuerpo["modelo"] is None and cuerpo["pruebas"] == []


@pytest.mark.parametrize("corrida", ["no-existe", "20261206-1030-enchufe-herramienta-9", "..%2Fentradas"])
def test_corrida_inexistente(cliente, corrida):
    for ruta in ("", "/informe", "/estado"):
        assert cliente.get(f"/api/corridas/{corrida}{ruta}").status_code == 404
    assert cliente.post(f"/api/corridas/{corrida}/ejecutar").status_code == 404


# --- Requirement: Informe de una corrida -------------------------------------


def test_corrida_sin_ejecutar(cliente):
    respuesta = cliente.get(f"/api/corridas/{HERRAMIENTA}/informe")
    assert respuesta.status_code == 404
    assert "todavía no se ha ejecutado" in respuesta.json()["detail"]
    assert cliente.get(f"/api/corridas/{HERRAMIENTA}/estado").json() == {
        "corrida": HERRAMIENTA,
        "variante": "correcto",
        "estado": "sin_ejecutar",
        "paso": None,
        "mensaje": None,
    }


def test_informe_de_una_corrida_ejecutada_antes_de_arrancar(raiz):
    assert orden_ejecucion([HERRAMIENTA, "--raiz", str(raiz)]) == 0
    cliente = TestClient(crear_app(raiz))
    assert cliente.get(f"/api/corridas/{HERRAMIENTA}/estado").json()["estado"] == "terminado"
    informe = cliente.get(f"/api/corridas/{HERRAMIENTA}/informe")
    assert informe.status_code == 200
    assert informe.json()["cobertura"]["con_prueba"] == {"numero": 3, "porcentaje": 75.0}
    assert [c["tiene_informe"] for c in cliente.get("/api/corridas").json()] == [True, False]


# --- Requirement: Lanzar el flujo --------------------------------------------


def test_ejecucion_sin_credenciales(cliente, raiz, monkeypatch):
    for nombre in list(os.environ):
        if "GITHUB" in nombre or "COPILOT" in nombre or nombre == "GH_TOKEN":
            monkeypatch.delenv(nombre, raising=False)

    lanzada = cliente.post(f"/api/corridas/{HERRAMIENTA}/ejecutar")
    assert lanzada.status_code == 202
    assert lanzada.json() == {
        "corrida": HERRAMIENTA,
        "variante": "correcto",
        "estado": "en_curso",
        "paso": "transformacion",
        "mensaje": None,
    }

    # El cliente de pruebas espera a que acabe la tarea en segundo plano.
    estado = cliente.get(f"/api/corridas/{HERRAMIENTA}/estado").json()
    assert estado == {"corrida": HERRAMIENTA, "variante": "correcto", "estado": "terminado", "paso": None, "mensaje": None}
    assert (raiz / "salidas" / HERRAMIENTA / "informe.json").is_file()
    informe = cliente.get(f"/api/corridas/{HERRAMIENTA}/informe").json()
    assert [f["veredicto"] for f in informe["requisitos"]] == ["cumple", "cumple", "falla", "sin_prueba"]


def test_ejecucion_de_la_referencia(cliente):
    assert cliente.post(f"/api/corridas/{REFERENCIA}/ejecutar").status_code == 202
    assert cliente.get(f"/api/corridas/{REFERENCIA}/estado").json()["estado"] == "terminado"
    informe = cliente.get(f"/api/corridas/{REFERENCIA}/informe").json()
    assert informe["pruebas_sin_requisito"] == ["test_la_telemetria_incluye_power"]


def test_ejecucion_que_falla_queda_en_el_estado(cliente, raiz):
    (raiz / "salidas" / HERRAMIENTA / "pruebas" / "test_enchufe.py").unlink()
    assert cliente.post(f"/api/corridas/{HERRAMIENTA}/ejecutar").status_code == 202
    estado = cliente.get(f"/api/corridas/{HERRAMIENTA}/estado").json()
    assert estado["estado"] == "error"
    assert "no tiene pruebas" in estado["mensaje"]
    assert cliente.get(f"/api/corridas/{HERRAMIENTA}/informe").status_code == 404


def test_una_corrida_en_curso_no_se_lanza_otra_vez(cliente):
    assert cliente.app.state.flujos.reservar(HERRAMIENTA) is True
    respuesta = cliente.post(f"/api/corridas/{HERRAMIENTA}/ejecutar")
    assert respuesta.status_code == 409
    assert cliente.get(f"/api/corridas/{HERRAMIENTA}/estado").json()["estado"] == "en_curso"


def test_se_puede_volver_a_lanzar_al_terminar(cliente):
    for _ in range(2):
        assert cliente.post(f"/api/corridas/{HERRAMIENTA}/ejecutar").status_code == 202
        assert cliente.get(f"/api/corridas/{HERRAMIENTA}/estado").json()["estado"] == "terminado"


# --- Prompts de una corrida (cambio prompts-en-la-web) ------------------------


def test_prompts_en_orden_con_sus_respuestas(cliente):
    mensajes = cliente.get(f"/api/corridas/{HERRAMIENTA}/prompts").json()
    assert [(m["numero"], m["tipo"]) for m in mensajes] == [(1, "sistema"), (2, "usuario"), (3, "correccion")]
    assert mensajes[0]["respuestas"] == []
    assert [r["archivo"] for r in mensajes[2]["respuestas"]] == ["03-respuesta.md", "03-submit_model.json"]
    assert "stat/enchufe/ESTADO" in mensajes[2]["contenido"]


def test_las_respuestas_vacias_no_se_incluyen(cliente, raiz):
    (raiz / "salidas" / HERRAMIENTA / "respuestas" / "02-respuesta.md").write_text("  \n", encoding="utf-8")
    mensajes = cliente.get(f"/api/corridas/{HERRAMIENTA}/prompts").json()
    assert [r["archivo"] for r in mensajes[1]["respuestas"]] == ["02-submit_model.json"]


def test_corrida_sin_prompts(cliente, raiz):
    shutil.rmtree(raiz / "salidas" / REFERENCIA / "prompts")
    assert cliente.get(f"/api/corridas/{REFERENCIA}/prompts").json() == []


def test_prompts_de_una_corrida_inexistente(cliente):
    assert cliente.get("/api/corridas/no-existe/prompts").status_code == 404


# --- Raíz de datos y contrato OpenAPI ----------------------------------------


def test_la_raiz_sale_de_req2model_raiz(raiz, monkeypatch):
    monkeypatch.setenv("REQ2MODEL_RAIZ", str(raiz))
    corridas = TestClient(crear_app()).get("/api/corridas").json()
    assert [c["corrida"] for c in corridas] == [HERRAMIENTA, REFERENCIA]


def test_raiz_sin_datos(tmp_path):
    cliente = TestClient(crear_app(tmp_path))
    assert cliente.get("/api/corridas").json() == []
    assert cliente.get("/api/dispositivos").json() == []
    assert cliente.get("/api/salud").status_code == 200


def test_openapi_incluye_las_rutas_de_corridas(cliente):
    rutas = cliente.get("/api/openapi.json").json()["paths"]
    assert {
        "/api/dispositivos",
        "/api/corridas",
        "/api/corridas/{corrida}",
        "/api/corridas/{corrida}/informe",
        "/api/corridas/{corrida}/ejecutar",
        "/api/corridas/{corrida}/estado",
        "/api/corridas/{corrida}/prompts",
    } <= set(rutas)


# --- Flujo: transformar, ejecutar e informar ---------------------------------


def test_el_flujo_avisa_de_cada_paso(raiz):
    pasos = []
    informe = flujo(carpeta_de(HERRAMIENTA, raiz), raiz, pasos.append)
    assert pasos == ["transformacion", "ejecucion", "informe"]
    assert informe["cobertura"]["requisitos"] == 4


def test_sin_orden_de_transformacion_se_usa_lo_guardado(raiz, monkeypatch):
    monkeypatch.setattr(modulo_flujo, "hay_transformacion", lambda: False)
    assert transformar(carpeta_de(HERRAMIENTA, raiz), raiz) is False


def test_la_referencia_no_se_transforma(raiz, monkeypatch):
    monkeypatch.setattr(modulo_flujo, "hay_transformacion", lambda: True)
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: pytest.fail("no debe llamar a la transformación"))
    assert transformar(carpeta_de(REFERENCIA, raiz), raiz) is False


def test_la_herramienta_se_transforma_con_la_orden(raiz, monkeypatch):
    llamadas = []

    def orden(argumentos, **opciones):
        llamadas.append((argumentos, opciones["env"]["REQ2MODEL_RAIZ"]))
        return subprocess.CompletedProcess(argumentos, 0, "", "")

    monkeypatch.setattr(modulo_flujo, "hay_transformacion", lambda: True)
    monkeypatch.setattr(subprocess, "run", orden)
    assert transformar(carpeta_de(HERRAMIENTA, raiz), raiz) is True
    assert llamadas[0][0][1:] == ["-m", "req2model.transformacion", HERRAMIENTA]
    assert llamadas[0][1] == str(raiz)


def test_transformacion_que_falla(raiz, monkeypatch):
    monkeypatch.setattr(modulo_flujo, "hay_transformacion", lambda: True)
    monkeypatch.setattr(
        subprocess, "run", lambda argumentos, **k: subprocess.CompletedProcess(argumentos, 1, "", "descripción inválida")
    )
    with pytest.raises(ErrorDeTransformacion, match="descripción inválida"):
        transformar(carpeta_de(HERRAMIENTA, raiz), raiz)
