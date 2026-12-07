"""Orden ``python -m req2model.transformacion <corrida>``: valida y transforma una corrida. **Sin IA.**"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .transformar import ErrorDeValidacion, transformar_corrida


def _raiz_por_defecto() -> Path:
    return Path(os.environ.get("REQ2MODEL_RAIZ", Path(__file__).resolve().parents[4]))


def resolver_corrida(corrida: str, raiz: Path) -> Path:
    """Resuelve ``corrida`` como ruta directa o como nombre dentro de ``<raiz>/salidas/``."""
    candidato = Path(corrida)
    if candidato.is_dir() or "/" in corrida or "\\" in corrida:
        return candidato
    return Path(raiz) / "salidas" / corrida


def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m req2model.transformacion",
        description="Valida descripcion.json y genera modelo.sysml y pruebas/ en una corrida.",
    )
    parser.add_argument("corrida", help="Nombre de la corrida en salidas/ o ruta a su carpeta")
    parser.add_argument("--raiz", type=Path, default=None, help="Raíz del repositorio o de datos")
    parser.add_argument("--schema", type=Path, default=None, help="Ruta alternativa al JSON Schema")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _argumentos(argv)
    raiz = (args.raiz or _raiz_por_defecto()).resolve()
    carpeta = resolver_corrida(args.corrida, raiz)
    ruta_schema = args.schema
    if ruta_schema is None and (raiz / "schemas" / "descripcion.schema.json").is_file():
        # El schema de la raíz indicada manda sobre el del repositorio.
        ruta_schema = raiz / "schemas" / "descripcion.schema.json"

    try:
        ruta_modelo, ruta_pruebas, avisos = transformar_corrida(carpeta, ruta_schema=ruta_schema)
    except ErrorDeValidacion as exc:
        print(json.dumps(exc.errores, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: no se pudo transformar {carpeta}: {exc}", file=sys.stderr)
        return 1

    for aviso in avisos:
        print(f"aviso sysmlpy: {aviso}", file=sys.stderr)
    print(f"Generado: {ruta_modelo} y {ruta_pruebas}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
