"""Pruebas del contrato: el schema de la descripción y el ejemplo del enchufe.

Comprueban que el ejemplo hecho a mano valida contra el schema y que el schema
rechaza descripciones que se salen del contrato. Las reglas de coherencia que el
schema no expresa son del validador (cambio `validador-y-transformacion`).
"""

import copy
import json
import os
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

RAIZ = Path(os.environ.get("REQ2MODEL_RAIZ", Path(__file__).resolve().parents[2]))
SCHEMA = RAIZ / "schemas" / "descripcion.schema.json"
EJEMPLO = RAIZ / "ejemplos" / "enchufe.descripcion.json"


def _cargar(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def validador() -> Draft202012Validator:
    return Draft202012Validator(_cargar(SCHEMA))


@pytest.fixture
def ejemplo() -> dict:
    return copy.deepcopy(_cargar(EJEMPLO))


def _errores(validador: Draft202012Validator, descripcion: dict) -> list:
    return list(validador.iter_errors(descripcion))


def test_el_schema_es_draft_2020_12_valido():
    schema = _cargar(SCHEMA)
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    Draft202012Validator.check_schema(schema)


def test_el_ejemplo_valida_contra_el_schema(validador, ejemplo):
    assert _errores(validador, ejemplo) == []


def test_el_ejemplo_cumple_lo_que_pide_la_spec(ejemplo):
    requisitos = ejemplo["requisitos"]
    assert ejemplo["version"] == "1.0"
    assert 3 <= len(requisitos) <= 5
    assert any("sin_prueba" in r for r in requisitos)


def test_rechaza_un_tipo_de_paso_inventado(validador, ejemplo):
    ejemplo["verificaciones"][0]["pasos"].append({"tipo": "ejecutar_script", "orden": "ls"})
    assert _errores(validador, ejemplo)


def test_rechaza_una_espera_sin_plazo(validador, ejemplo):
    pasos = ejemplo["verificaciones"][0]["pasos"]
    espera = next(p for p in pasos if p["tipo"] == "esperar_mensaje")
    del espera["plazo_ms"]
    assert _errores(validador, ejemplo)


@pytest.mark.parametrize(
    "ruta",
    [
        (),
        ("dispositivo",),
        ("requisitos", 0),
        ("verificaciones", 0),
        ("verificaciones", 0, "pasos", 1),
    ],
    ids=["raiz", "dispositivo", "requisito", "verificacion", "paso"],
)
def test_rechaza_una_propiedad_desconocida(validador, ejemplo, ruta):
    destino = ejemplo
    for clave in ruta:
        destino = destino[clave]
    destino["propiedad_inventada"] = True
    assert _errores(validador, ejemplo)
