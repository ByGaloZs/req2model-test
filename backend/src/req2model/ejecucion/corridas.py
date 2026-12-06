"""Localización y lectura de las corridas guardadas (spec ``salidas-guardadas``)."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

CORRECTO = "correcto"
NOMBRE_CORRIDA = re.compile(r"\d{8}-\d{4}-[a-z0-9_-]+-(?:herramienta|referencia)-\d+")
VARIANTE = re.compile(r"correcto|E\d{2}")


class CorridaNoEncontrada(LookupError):
    """El nombre no tiene la forma de una corrida o no hay ninguna corrida con ese nombre."""


def raiz_por_defecto() -> Path:
    """Raíz de datos (``entradas/``, ``salidas/``): ``REQ2MODEL_RAIZ`` o la raíz del repositorio."""
    return Path(os.environ.get("REQ2MODEL_RAIZ", Path(__file__).resolve().parents[4]))


def carpeta_de(corrida: str, raiz: Path) -> Path:
    """Devuelve ``<raiz>/salidas/<corrida>/`` si es una corrida guardada."""
    # El nombre se comprueba antes de tocar el disco: llega tal cual desde la API.
    if not NOMBRE_CORRIDA.fullmatch(corrida):
        raise CorridaNoEncontrada(f"nombre de corrida no válido: {corrida!r}")
    carpeta = Path(raiz) / "salidas" / corrida
    if not (carpeta / "meta.json").is_file():
        raise CorridaNoEncontrada(f"no existe la corrida {corrida} en {Path(raiz) / 'salidas'}")
    return carpeta


def listar(raiz: Path) -> list[Path]:
    """Carpetas de las corridas guardadas en ``<raiz>/salidas/``, ordenadas por nombre."""
    salidas = Path(raiz) / "salidas"
    if not salidas.is_dir():
        return []
    return sorted(
        c for c in salidas.iterdir() if NOMBRE_CORRIDA.fullmatch(c.name) and (c / "meta.json").is_file()
    )


def leer_json(ruta: Path) -> Any:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def escribir_json(ruta: Path, datos: Any) -> None:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
