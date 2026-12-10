"""La web se prueba con respuestas reales de la API.

``web/src/datos-de-prueba/respuestas-api.json`` guarda lo que responde la API sobre las
corridas de ejemplo después de ejecutar la de la herramienta. Las pruebas de la web
simulan ``fetch`` con ese archivo, y esta prueba comprueba que sigue al día.

Para regenerarlo después de cambiar la API o las corridas de ejemplo:

    REQ2MODEL_ACTUALIZAR_RESPUESTAS=1 python -m pytest tests/test_respuestas_para_la_web.py
"""

import json
import os
from pathlib import Path

import pytest
from datos_ejemplo import HERRAMIENTA, REFERENCIA, copiar_datos
from fastapi.testclient import TestClient

from req2model.api import crear_app
from req2model.ejecucion import flujo as modulo_flujo

ARCHIVO = Path(__file__).resolve().parents[2] / "web" / "src" / "datos-de-prueba" / "respuestas-api.json"


def respuestas(raiz: Path) -> dict:
    cliente = TestClient(crear_app(raiz))
    assert cliente.post(f"/api/corridas/{HERRAMIENTA}/ejecutar").status_code == 202
    rutas = [
        "/api/dispositivos",
        "/api/corridas",
        f"/api/corridas/{HERRAMIENTA}",
        f"/api/corridas/{HERRAMIENTA}/informe",
        f"/api/corridas/{HERRAMIENTA}/estado",
        f"/api/corridas/{REFERENCIA}",
        f"/api/corridas/{REFERENCIA}/estado",
        f"/api/corridas/{HERRAMIENTA}/prompts",
        f"/api/corridas/{REFERENCIA}/prompts",
        "/api/demo",
    ]
    return {
        "herramienta": HERRAMIENTA,
        "referencia": REFERENCIA,
        "rutas": {ruta: cliente.get(ruta).json() for ruta in rutas},
    }


def test_las_respuestas_guardadas_para_la_web_estan_al_dia(tmp_path, monkeypatch):
    monkeypatch.setattr(modulo_flujo, "hay_transformacion", lambda: False)
    # Sin token: la demo aparece sin generación disponible, sea cual sea el entorno de quien la ejecuta.
    for variable in ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN", "REQ2MODEL_DEMO_ERROR"):
        monkeypatch.delenv(variable, raising=False)
    actuales = respuestas(copiar_datos(tmp_path))
    if os.environ.get("REQ2MODEL_ACTUALIZAR_RESPUESTAS"):
        ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
        ARCHIVO.write_text(json.dumps(actuales, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not ARCHIVO.is_file():
        pytest.skip("no está web/src/datos-de-prueba/respuestas-api.json")
    guardadas = json.loads(ARCHIVO.read_text(encoding="utf-8"))
    assert guardadas == actuales, "regenera el archivo con REQ2MODEL_ACTUALIZAR_RESPUESTAS=1 (ver la cabecera)"
