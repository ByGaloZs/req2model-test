"""Transformación determinista de una descripción validada a SysML v2 y pytest. **Sin IA.**"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader

from req2model.validacion import Error, validar

from .sysml import comprobar_modelo_sysml, generar_modelo_sysml

_PLANTILLAS = Path(__file__).resolve().parent / "plantillas"


class ErrorDeValidacion(ValueError):
    """La descripción no cumple el schema o las reglas de coherencia del contrato."""

    def __init__(self, errores: list[Error]) -> None:
        self.errores = errores
        super().__init__(json.dumps(errores, ensure_ascii=False))


def _a_python(valor: Any) -> str:
    return repr(valor)


def _entorno() -> Environment:
    entorno = Environment(
        loader=FileSystemLoader(str(_PLANTILLAS)),
        autoescape=False,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    entorno.filters["a_python"] = _a_python
    return entorno


def generar_pruebas_pytest(descripcion: dict[str, Any]) -> str:
    """Genera el archivo ``test_<dispositivo>.py`` con plantillas fijas por paso."""
    dispositivo = descripcion["dispositivo"]
    temas_salida = tuple(
        t["tema"] for t in descripcion.get("temas", []) if t.get("direccion") == "salida"
    )
    verificaciones = [
        {
            "id": ver["id"],
            "sysml_id": ver["id"].replace("-", "_"),
            "verifica": ver["verifica"],
            "pasos": ver["pasos"],
        }
        for ver in descripcion.get("verificaciones", [])
    ]
    plantilla = _entorno().get_template("pruebas.py.j2")
    return plantilla.render(
        dispositivo_id=dispositivo["id"],
        dispositivo_nombre=dispositivo["nombre"],
        temas_salida=temas_salida,
        verificaciones=verificaciones,
    )


def transformar_descripcion(
    descripcion: dict[str, Any],
    carpeta_destino: Path,
    ruta_schema: Path | None = None,
) -> tuple[Path, Path, list[str]]:
    """Valida ``descripcion`` y escribe ``modelo.sysml`` y ``pruebas/test_<dispositivo>.py``."""
    errores = validar(descripcion, ruta_schema)
    if errores:
        raise ErrorDeValidacion(errores)

    carpeta_destino = Path(carpeta_destino)
    modelo = generar_modelo_sysml(descripcion)
    avisos = comprobar_modelo_sysml(modelo)
    pruebas = generar_pruebas_pytest(descripcion)

    carpeta_destino.mkdir(parents=True, exist_ok=True)
    ruta_modelo = carpeta_destino / "modelo.sysml"
    ruta_modelo.write_text(modelo, encoding="utf-8")

    carpeta_pruebas = carpeta_destino / "pruebas"
    carpeta_pruebas.mkdir(parents=True, exist_ok=True)
    ruta_pruebas = carpeta_pruebas / f"test_{descripcion['dispositivo']['id']}.py"
    ruta_pruebas.write_text(pruebas, encoding="utf-8")
    # Las pruebas de una transformación anterior (quizá con otro dispositivo.id) no deben ejecutarse.
    # Se borran después de escribir las nuevas para no dejar la corrida sin pruebas si falla la escritura.
    for antigua in carpeta_pruebas.glob("test_*.py"):
        if antigua != ruta_pruebas:
            antigua.unlink()

    return ruta_modelo, ruta_pruebas, avisos


def transformar_corrida(carpeta: Path, ruta_schema: Path | None = None) -> tuple[Path, Path, list[str]]:
    """Valida ``<carpeta>/descripcion.json`` y genera el modelo y las pruebas en ``<carpeta>``."""
    carpeta = Path(carpeta)
    ruta_desc = carpeta / "descripcion.json"
    if not ruta_desc.is_file():
        raise FileNotFoundError(f"No existe {ruta_desc}")
    descripcion = json.loads(ruta_desc.read_text(encoding="utf-8"))
    return transformar_descripcion(descripcion, carpeta, ruta_schema=ruta_schema)
