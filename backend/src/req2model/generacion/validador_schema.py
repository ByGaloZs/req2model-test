"""Doble del validador: solo aplica el JSON Schema de la descripción.

Lo usa el bucle de corrección mientras el validador real (cambio
``validador-y-transformacion``) no está en ``main``. Devuelve los errores en el
formato del contrato (spec ``descripcion-estructurada``): ``ruta`` (JSON Pointer),
``codigo`` y ``mensaje``. No comprueba las reglas de coherencia.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

Error = dict[str, str]
Validador = Callable[[Any], list[Error]]


def _puntero(partes) -> str:
    return "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in partes)


def _mensaje(error: ValidationError) -> str:
    v = error.validator
    if v == "required":
        faltan = [c for c in error.validator_value if c not in (error.instance or {})]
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
    """El error dice que el elemento no es de esa forma (su ``tipo`` no coincide)."""
    return list(error.relative_path)[:1] == ["tipo"] or (
        error.validator == "required" and "tipo" in error.validator_value and "tipo" not in (error.instance or {})
    )


def _concretar(error: ValidationError) -> list[ValidationError]:
    """En un ``oneOf`` de pasos, quedarse con los errores de la forma cuyo ``tipo`` coincide.

    Así, a un ``esperar_mensaje`` sin ``plazo_ms`` se le dice que falta ``plazo_ms`` en
    lugar de que no encaja en ninguna de las nueve formas de paso.
    """
    if error.validator in ("oneOf", "anyOf") and error.context:
        ramas: dict[Any, list[ValidationError]] = {}
        for e in error.context:
            ramas.setdefault(e.schema_path[0], []).append(e)
        candidatas = [es for es in ramas.values() if not any(_es_de_tipo(e) for e in es)]
        if len(candidatas) == 1:
            return [c for e in candidatas[0] for c in _concretar(e)]
    return [error]


def validador_de_schema(ruta_schema: Path) -> Validador:
    schema = json.loads(Path(ruta_schema).read_text(encoding="utf-8"))
    validador = Draft202012Validator(schema)

    def validar(descripcion: Any) -> list[Error]:
        errores = [c for e in validador.iter_errors(descripcion) for c in _concretar(e)]
        errores.sort(key=lambda e: list(map(str, e.absolute_path)))
        return [
            {"ruta": _puntero(e.absolute_path), "codigo": "schema", "mensaje": _mensaje(e)}
            for e in errores
        ]

    return validar
