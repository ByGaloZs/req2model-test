"""Escenarios del cambio ``demo-en-vivo``: la demo en ``demo/``, generar, ejecutar y reiniciar."""

import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import pytest
from datos_ejemplo import HERRAMIENTA, REFERENCIA, copiar_datos
from fastapi.testclient import TestClient

from req2model.api import crear_app
from req2model.api.demo import siguiente_repeticion
from req2model.ejecucion import flujo as modulo_flujo
from req2model.ejecucion.corridas import carpeta_de, listar, listar_demo
from req2model.ejecucion.flujo import pendientes, transformar
from req2model.generacion.cliente import ClienteLLMFalso, SinCredenciales, llamar_submit, solo_texto
from req2model.generacion.corrida import nombre_corrida

REPOSITORIO = Path(__file__).resolve().parents[2]
EJEMPLO = json.loads((REPOSITORIO / "ejemplos" / "enchufe.descripcion.json").read_text(encoding="utf-8"))
VARIABLES_TOKEN = ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")


@pytest.fixture(autouse=True)
def _sin_transformacion_en_doble(monkeypatch):
    monkeypatch.setattr(modulo_flujo, "hay_transformacion", lambda: False)


@pytest.fixture(autouse=True)
def _sin_token(monkeypatch):
    for variable in VARIABLES_TOKEN:
        monkeypatch.delenv(variable, raising=False)


@pytest.fixture
def raiz(tmp_path) -> Path:
    """Datos de ejemplo con una demo: las dos corridas de ejemplo, generadas y sin ejecutar."""
    raiz = copiar_datos(tmp_path)
    shutil.copytree(REPOSITORIO / "schemas", raiz / "schemas")
    for corrida in (HERRAMIENTA, REFERENCIA):
        shutil.copytree(raiz / "salidas" / corrida, raiz / "demo" / corrida)
    return raiz


def cliente_con(raiz, turnos=None, crear_cliente=None) -> TestClient:
    crear = crear_cliente or (lambda modelo: ClienteLLMFalso(turnos or [llamar_submit(EJEMPLO)] * 3, modelo=modelo))
    return TestClient(crear_app(raiz, crear_cliente=crear))


@pytest.fixture
def cliente(raiz) -> TestClient:
    return cliente_con(raiz)


@pytest.fixture
def con_token(monkeypatch):
    monkeypatch.setenv("COPILOT_GITHUB_TOKEN", "token-de-prueba")


# --- Requirement: Corridas de la demo (salidas-guardadas) --------------------


def test_la_evaluacion_y_el_flujo_no_ven_la_demo(raiz):
    assert [c.name for c in listar(raiz)] == [HERRAMIENTA, REFERENCIA]
    assert [c.parent.name for c in listar_demo(raiz)] == ["demo", "demo"]
    assert all(c.parent.name == "salidas" for c in pendientes(raiz))


def test_el_prefijo_demo_lleva_a_la_carpeta_de_la_demo(raiz):
    assert carpeta_de(f"demo-{HERRAMIENTA}", raiz) == raiz / "demo" / HERRAMIENTA
    assert carpeta_de(HERRAMIENTA, raiz) == raiz / "salidas" / HERRAMIENTA


def test_la_transformacion_de_la_demo_recibe_la_ruta(raiz, monkeypatch):
    llamadas = []

    def orden(argumentos, **opciones):
        llamadas.append(argumentos)
        return subprocess.CompletedProcess(argumentos, 0, "", "")

    monkeypatch.setattr(modulo_flujo, "hay_transformacion", lambda: True)
    monkeypatch.setattr(subprocess, "run", orden)
    transformar(raiz / "demo" / HERRAMIENTA, raiz)
    assert llamadas[0][-1] == str(raiz / "demo" / HERRAMIENTA)


# --- Requirement: Corridas de la demo (api-backend) --------------------------


def test_corridas_de_la_demo_sin_ejecutar(cliente):
    demo = cliente.get("/api/demo").json()
    assert [(c["corrida"], c["tiene_informe"]) for c in demo["corridas"]] == [
        (f"demo-{HERRAMIENTA}", False),
        (f"demo-{REFERENCIA}", False),
    ]
    assert [c["corrida"] for c in cliente.get("/api/corridas").json()] == [HERRAMIENTA, REFERENCIA]


def test_ejecutar_una_corrida_de_la_demo(cliente, raiz):
    corrida = f"demo-{HERRAMIENTA}"
    assert cliente.get(f"/api/corridas/{corrida}").json()["meta"]["rama"] == "herramienta"
    assert cliente.post(f"/api/corridas/{corrida}/ejecutar").status_code == 202
    assert cliente.get(f"/api/corridas/{corrida}/estado").json()["estado"] == "terminado"
    assert (raiz / "demo" / HERRAMIENTA / "informe.json").is_file()
    assert cliente.get(f"/api/corridas/{corrida}/informe").status_code == 200
    assert not (raiz / "salidas" / HERRAMIENTA / "informe.json").exists()


# --- Requirement: Generar en la demo -----------------------------------------


def test_sin_token_no_se_puede_generar(cliente):
    demo = cliente.get("/api/demo").json()
    assert demo["generacion_disponible"] is False
    assert "COPILOT_GITHUB_TOKEN" in demo["motivo"]
    respuesta = cliente.post("/api/demo/generar", json={"dispositivo": "enchufe", "rama": "herramienta"})
    assert respuesta.status_code == 503


def test_genera_en_la_demo_y_no_en_salidas(cliente, raiz, con_token):
    assert cliente.get("/api/demo").json()["generacion_disponible"] is True
    respuesta = cliente.post("/api/demo/generar", json={"dispositivo": "enchufe", "rama": "herramienta"})
    assert respuesta.status_code == 202
    assert respuesta.json()["estado"] == "en_curso"
    estado = cliente.get("/api/demo/generar/enchufe/herramienta").json()
    assert estado["estado"] == "terminado", estado
    nombre = estado["corrida"].removeprefix("demo-")
    assert (raiz / "demo" / nombre / "descripcion.json").is_file()
    assert [c.name for c in listar(raiz)] == [HERRAMIENTA, REFERENCIA]
    nueva = next(c for c in cliente.get("/api/demo").json()["corridas"] if c["corrida"] == estado["corrida"])
    assert nueva["tiene_informe"] is False


def test_genera_la_referencia(cliente, raiz, con_token):
    cliente = cliente_con(raiz, turnos=[solo_texto("```sysml\npackage P {}\n```")])
    cliente.post("/api/demo/generar", json={"dispositivo": "enchufe", "rama": "referencia"})
    estado = cliente.get("/api/demo/generar/enchufe/referencia").json()
    assert estado["estado"] == "terminado", estado
    assert "-referencia-" in estado["corrida"]


def test_una_generacion_en_curso_no_se_lanza_otra_vez(cliente, con_token):
    assert cliente.app.state.generaciones.reservar("enchufe", "herramienta") is True
    respuesta = cliente.post("/api/demo/generar", json={"dispositivo": "enchufe", "rama": "herramienta"})
    assert respuesta.status_code == 409


def test_dispositivo_inexistente(cliente, con_token):
    respuesta = cliente.post("/api/demo/generar", json={"dispositivo": "no-existe", "rama": "herramienta"})
    assert respuesta.status_code == 404
    assert cliente.get("/api/demo/generar/../herramienta").status_code == 404


def test_el_fallo_de_la_generacion_queda_en_el_estado(raiz, con_token):
    def sin_credenciales(_modelo):
        raise SinCredenciales("el servicio de Copilot rechazó las credenciales")

    cliente = cliente_con(raiz, crear_cliente=sin_credenciales)
    cliente.post("/api/demo/generar", json={"dispositivo": "enchufe", "rama": "herramienta"})
    estado = cliente.get("/api/demo/generar/enchufe/herramienta").json()
    assert estado["estado"] == "error"
    assert "rechazó las credenciales" in estado["mensaje"]
    assert len(listar_demo(raiz)) == 2


def test_dos_generaciones_en_el_mismo_minuto_no_chocan(tmp_path):
    fecha = datetime.now().astimezone()
    (tmp_path / nombre_corrida(fecha, "enchufe", "herramienta", 1)).mkdir()
    assert siguiente_repeticion(tmp_path, fecha, "enchufe", "herramienta") == 2


# --- Requirement: Reiniciar la demo ------------------------------------------


def test_reiniciar_despues_de_ensayar(cliente, raiz, con_token):
    cliente.post("/api/demo/generar", json={"dispositivo": "enchufe", "rama": "herramienta"})
    generada = cliente.get("/api/demo/generar/enchufe/herramienta").json()["corrida"]
    for corrida in (f"demo-{HERRAMIENTA}", f"demo-{REFERENCIA}"):
        cliente.post(f"/api/corridas/{corrida}/ejecutar")
    salidas_antes = sorted(p.relative_to(raiz) for p in (raiz / "salidas").rglob("*"))

    respuesta = cliente.post("/api/demo/reiniciar")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"borradas": [f"demo-{HERRAMIENTA}", f"demo-{REFERENCIA}", generada]}
    assert listar_demo(raiz) == []
    assert cliente.get("/api/demo").json()["corridas"] == []
    assert cliente.get(f"/api/corridas/demo-{HERRAMIENTA}/estado").status_code == 404
    assert sorted(p.relative_to(raiz) for p in (raiz / "salidas").rglob("*")) == salidas_antes


def test_no_se_reinicia_con_algo_en_curso(cliente):
    cliente.app.state.flujos.reservar(f"demo-{HERRAMIENTA}")
    assert cliente.post("/api/demo/reiniciar").status_code == 409
    assert (cliente.get("/api/demo").json()["corridas"][0]["corrida"]) == f"demo-{HERRAMIENTA}"
