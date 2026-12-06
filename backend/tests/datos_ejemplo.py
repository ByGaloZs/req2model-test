"""Corridas de ejemplo escritas a mano (``tests/datos/``): doble del resto del flujo.

Las usan las pruebas de la ejecución, el informe y la API. ``copiar_datos`` deja una
copia en un directorio temporal, porque ejecutar una corrida escribe dentro de ella.
"""

from __future__ import annotations

import shutil
from pathlib import Path

DATOS = Path(__file__).resolve().parent / "datos"
HERRAMIENTA = "20261206-1030-enchufe-herramienta-1"
REFERENCIA = "20261206-1035-enchufe-referencia-1"
CORRIDAS = [HERRAMIENTA, REFERENCIA]


def copiar_datos(destino: Path) -> Path:
    """Copia ``entradas/`` y ``salidas/`` de ejemplo a ``destino``, que queda como raíz de datos."""
    for carpeta in ("entradas", "salidas"):
        shutil.copytree(DATOS / carpeta, Path(destino) / carpeta)
    return Path(destino)
