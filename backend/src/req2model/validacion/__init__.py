"""Etapa 2: validación. **Sin IA.**

Comprueba la descripción estructurada con JSON Schema y reglas de coherencia, y devuelve
la lista de errores en el formato del contrato.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .reglas import validar_reglas
from .schema import Error, Validador, validador_de_schema

__all__ = ["Error", "Validador", "crear_validador", "ruta_schema_por_defecto", "validar"]


def ruta_schema_por_defecto() -> Path:
    """Localiza ``schemas/descripcion.schema.json`` en ``REQ2MODEL_RAIZ`` o en el repo."""
    raiz_env = os.environ.get("REQ2MODEL_RAIZ")
    if raiz_env:
        candidato = Path(raiz_env) / "schemas" / "descripcion.schema.json"
        if candidato.is_file():
            return candidato
    return Path(__file__).resolve().parents[4] / "schemas" / "descripcion.schema.json"


def crear_validador(ruta_schema: Path | None = None) -> Validador:
    """Devuelve un validador completo (schema + reglas de coherencia)."""
    validar_schema = validador_de_schema(ruta_schema or ruta_schema_por_defecto())

    def _validar(descripcion: Any) -> list[Error]:
        errores = validar_schema(descripcion)
        if errores:
            return errores
        return validar_reglas(descripcion)

    return _validar


def validar(descripcion: Any, ruta_schema: Path | None = None) -> list[Error]:
    """Valida ``descripcion`` con el JSON Schema y, si pasa, con todas las reglas."""
    return crear_validador(ruta_schema)(descripcion)
