"""Validación contra el JSON Schema de la descripción estructurada. **Sin IA.**"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

Error = dict[str, str]
Validador = Callable[[Any], list[Error]]


def puntero(partes: list[str | int] | tuple[str | int, ...] | Any) -> str:
    """Convierte una secuencia de claves/índices en un JSON Pointer RFC 6901."""
    return "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in partes)


def clave_orden(error: Error) -> tuple:
    """Clave para ordenar errores por ruta, con los índices como números, y luego por código."""
    segmentos = tuple(
        (0, int(trozo), "") if trozo.isdigit() else (1, 0, trozo) for trozo in error["ruta"].split("/")
    )
    return (segmentos, error["codigo"], error["mensaje"])


def _mensaje(error: ValidationError) -> str:
    v = error.validator
    if v == "required":
        instancia = error.instance if isinstance(error.instance, dict) else {}
        faltan = [c for c in error.validator_value if c not in instancia]
        return f"Falta el campo obligatorio {', '.join(repr(c) for c in faltan)}."
    if v == "additionalProperties":
        return f"Propiedad no declarada en el schema: {error.message}"
    if v in ("oneOf", "anyOf"):
        return (
            "El elemento no encaja en ninguna de las formas permitidas "
            f"(revisa el campo 'tipo' y los campos obligatorios de ese tipo): {error.message}"
        )
    return f"No cumple el schema ({v}): {error.message}"


def _es_de_tipo(error: ValidationError) -> bool:
    """Indica si el error se debe a que el campo ``tipo`` no coincide con la rama."""
    return list(error.relative_path)[:1] == ["tipo"] or (
        error.validator == "required"
        and "tipo" in error.validator_value
        and "tipo" not in (error.instance if isinstance(error.instance, dict) else {})
    )


def _concretar(error: ValidationError) -> list[ValidationError]:
    """En un ``oneOf``/``anyOf`` de pasos, selecciona la rama cuyo ``tipo`` coincide."""
    if error.validator in ("oneOf", "anyOf") and error.context:
        ramas: dict[Any, list[ValidationError]] = {}
        for e in error.context:
            ramas.setdefault(e.schema_path[0], []).append(e)
        candidatas = [es for es in ramas.values() if not any(_es_de_tipo(e) for e in es)]
        if len(candidatas) == 1:
            return [c for e in candidatas[0] for c in _concretar(e)]
    return [error]


def validador_de_schema(ruta_schema: Path) -> Validador:
    """Crea una función que valida descripciones contra ``ruta_schema``."""
    schema = json.loads(Path(ruta_schema).read_text(encoding="utf-8"))
    validador = Draft202012Validator(schema)

    def validar_schema(descripcion: Any) -> list[Error]:
        errores = [c for e in validador.iter_errors(descripcion) for c in _concretar(e)]
        salida = [
            {"ruta": puntero(e.absolute_path), "codigo": "schema", "mensaje": _mensaje(e)}
            for e in errores
        ]
        salida.sort(key=clave_orden)
        return salida

    return validar_schema
