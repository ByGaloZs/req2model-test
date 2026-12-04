import copy
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from req2model.generacion.generar import Entradas
from req2model.generacion.validador_schema import validador_de_schema

RAIZ = Path(os.environ.get("REQ2MODEL_RAIZ", Path(__file__).resolve().parents[3]))
SCHEMA = RAIZ / "schemas" / "descripcion.schema.json"
EJEMPLO = RAIZ / "ejemplos" / "enchufe.descripcion.json"
FECHA = datetime(2026, 12, 6, 10, 30, tzinfo=timezone(timedelta(hours=1)))


@pytest.fixture
def ejemplo() -> dict:
    return copy.deepcopy(json.loads(EJEMPLO.read_text(encoding="utf-8")))


@pytest.fixture
def sin_plazo(ejemplo) -> dict:
    """El ejemplo con un error del schema: un esperar_mensaje sin plazo_ms."""
    erronea = copy.deepcopy(ejemplo)
    del erronea["verificaciones"][0]["pasos"][2]["plazo_ms"]
    return erronea


@pytest.fixture(scope="session")
def validador_schema():
    return validador_de_schema(SCHEMA)


@pytest.fixture
def entradas() -> Entradas:
    carpeta = RAIZ / "entradas" / "enchufe"
    return Entradas("enchufe", carpeta / "requisitos.json", carpeta / "contexto.md", RAIZ)
