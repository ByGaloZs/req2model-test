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
# Las corridas de la demo viven en <raiz>/demo/ y en la API se nombran «demo-<corrida>»
# (cambio demo-en-vivo). listar() no las incluye: ni la evaluación ni el flujo las ven.
PREFIJO_DEMO = "demo-"


class CorridaNoEncontrada(LookupError):
    """El nombre no tiene la forma de una corrida o no hay ninguna corrida con ese nombre."""


def raiz_por_defecto() -> Path:
    """Raíz de datos (``entradas/``, ``salidas/``): ``REQ2MODEL_RAIZ`` o la raíz del repositorio."""
    return Path(os.environ.get("REQ2MODEL_RAIZ", Path(__file__).resolve().parents[4]))


def carpeta_de(corrida: str, raiz: Path) -> Path:
    """Devuelve ``<raiz>/salidas/<corrida>/`` si es una corrida guardada.

    Con el prefijo ``demo-`` devuelve ``<raiz>/demo/<corrida>/``.
    """
    base, nombre = ("demo", corrida[len(PREFIJO_DEMO) :]) if corrida.startswith(PREFIJO_DEMO) else ("salidas", corrida)
    # El nombre se comprueba antes de tocar el disco: llega tal cual desde la API.
    if not NOMBRE_CORRIDA.fullmatch(nombre):
        raise CorridaNoEncontrada(f"nombre de corrida no válido: {corrida!r}")
    carpeta = Path(raiz) / base / nombre
    if not (carpeta / "meta.json").is_file():
        raise CorridaNoEncontrada(f"no existe la corrida {nombre} en {Path(raiz) / base}")
    return carpeta


def _corridas_en(carpeta: Path) -> list[Path]:
    if not carpeta.is_dir():
        return []
    return sorted(c for c in carpeta.iterdir() if NOMBRE_CORRIDA.fullmatch(c.name) and (c / "meta.json").is_file())


def listar(raiz: Path) -> list[Path]:
    """Carpetas de las corridas guardadas en ``<raiz>/salidas/``, ordenadas por nombre."""
    return _corridas_en(Path(raiz) / "salidas")


def listar_demo(raiz: Path) -> list[Path]:
    """Carpetas de las corridas de la demo en ``<raiz>/demo/``, ordenadas por nombre."""
    return _corridas_en(Path(raiz) / "demo")


def leer_json(ruta: Path) -> Any:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def escribir_json(ruta: Path, datos: Any) -> None:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
