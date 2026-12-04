"""Escenarios de la spec api-backend."""

import pytest
from fastapi.testclient import TestClient

from req2model.api import crear_app


@pytest.fixture
def cliente() -> TestClient:
    return TestClient(crear_app())


def test_salud_responde_ok_con_version(cliente: TestClient) -> None:
    respuesta = cliente.get("/api/salud")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "ok"
    assert cuerpo["version"] == "0.1.0"


def test_openapi_incluye_salud(cliente: TestClient) -> None:
    respuesta = cliente.get("/api/openapi.json")
    assert respuesta.status_code == 200
    contrato = respuesta.json()
    assert contrato["openapi"].startswith("3.")
    assert "/api/salud" in contrato["paths"]


def test_docs_interactivas(cliente: TestClient) -> None:
    respuesta = cliente.get("/api/docs")
    assert respuesta.status_code == 200
    assert "text/html" in respuesta.headers["content-type"]


def test_ruta_sin_prefijo_da_404(cliente: TestClient) -> None:
    assert cliente.get("/salud").status_code == 404


def test_arranca_sin_variables_de_github(monkeypatch: pytest.MonkeyPatch) -> None:
    import os

    for nombre in list(os.environ):
        if "GITHUB" in nombre or "COPILOT" in nombre or nombre == "GH_TOKEN":
            monkeypatch.delenv(nombre, raising=False)
    respuesta = TestClient(crear_app()).get("/api/salud")
    assert respuesta.status_code == 200
