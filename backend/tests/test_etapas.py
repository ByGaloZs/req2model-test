"""La estructura de etapas del ADR 0001 existe y separa la IA del resto."""

import ast
import importlib
from pathlib import Path

import pytest

ETAPAS_SIN_IA = ["validacion", "transformacion", "ejecucion"]


@pytest.mark.parametrize("etapa", ["generacion", *ETAPAS_SIN_IA])
def test_etapa_importable_y_documentada(etapa: str) -> None:
    modulo = importlib.import_module(f"req2model.{etapa}")
    assert modulo.__doc__
    esperado = "Usa IA" if etapa == "generacion" else "Sin IA"
    assert esperado in modulo.__doc__


@pytest.mark.parametrize("etapa", ETAPAS_SIN_IA)
def test_etapas_sin_ia_no_importan_generacion(etapa: str) -> None:
    raiz = Path(importlib.import_module(f"req2model.{etapa}").__file__).parent
    for archivo in raiz.rglob("*.py"):
        arbol = ast.parse(archivo.read_text(encoding="utf-8"))
        for nodo in ast.walk(arbol):
            nombres = []
            if isinstance(nodo, ast.Import):
                nombres = [a.name for a in nodo.names]
            elif isinstance(nodo, ast.ImportFrom) and nodo.module:
                nombres = [nodo.module]
            assert not any("generacion" in n for n in nombres), archivo
