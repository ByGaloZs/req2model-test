"""Transformación a modelo SysML v2 en notación textual y comprobación con sysmlpy. **Sin IA.**"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import sysmlpy
from jinja2 import Environment, FileSystemLoader

_PLANTILLAS = Path(__file__).resolve().parent / "plantillas"


def _entorno() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(_PLANTILLAS)),
        autoescape=False,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )


def _a_pascal(identificador: str) -> str:
    return "".join(trozo.capitalize() for trozo in identificador.split("_") if trozo)


def _limpiar_doc(texto: str) -> str:
    """Evita que el contenido rompa los comentarios de bloque ``/* ... */``."""
    return " ".join(texto.replace("/*", "/ *").replace("*/", "* /").splitlines()).strip()


def _id_sysml(identificador: str) -> str:
    return identificador.replace("-", "_")


def generar_modelo_sysml(descripcion: dict[str, Any]) -> str:
    """Genera el modelo SysML v2 en notación textual a partir de una descripción válida."""
    dispositivo = descripcion["dispositivo"]
    dispositivo_tipo = _a_pascal(dispositivo["id"])
    partes = [
        {
            "id": parte["id"],
            "tipo": _a_pascal(parte["id"]),
            "doc": _limpiar_doc(parte.get("descripcion", "")),
        }
        for parte in descripcion.get("partes", [])
    ]
    requisitos = [
        {
            "sysml_id": _id_sysml(req["id"]),
            "doc": _limpiar_doc(req["texto"]),
        }
        for req in descripcion.get("requisitos", [])
    ]
    verificaciones = [
        {
            "sysml_id": _id_sysml(ver["id"]),
            "verifica_sysml": _id_sysml(ver["verifica"]),
        }
        for ver in descripcion.get("verificaciones", [])
    ]

    plantilla = _entorno().get_template("modelo.sysml.j2")
    return plantilla.render(
        paquete=dispositivo_tipo,
        dispositivo_id=dispositivo["id"],
        dispositivo_tipo=dispositivo_tipo,
        dispositivo_doc=_limpiar_doc(dispositivo["nombre"]),
        partes=partes,
        requisitos=requisitos,
        verificaciones=verificaciones,
    )


def comprobar_modelo_sysml(texto: str) -> list[str]:
    """Comprueba la sintaxis y semántica básica del modelo SysML v2 con ``sysmlpy``."""
    modelo, errores = sysmlpy.parse(texto)
    if errores or modelo is None:
        return [str(e) for e in errores] or ["sysmlpy no pudo analizar el modelo"]
    incidencias = sysmlpy.analyze(modelo)
    return [str(i) for i in incidencias if getattr(i, "severity", "error") == "error"]
