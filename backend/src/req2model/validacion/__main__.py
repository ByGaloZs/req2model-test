"""Orden ``python -m req2model.validacion <ruta>``: valida una descripción en JSON. **Sin IA.**"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import validar


def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m req2model.validacion",
        description="Valida una descripción estructurada contra el JSON Schema y las reglas de coherencia.",
    )
    parser.add_argument("ruta", type=Path, help="Archivo JSON de la descripción estructurada")
    parser.add_argument("--schema", type=Path, default=None, help="Ruta alternativa al JSON Schema")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _argumentos(argv)
    try:
        contenido = args.ruta.read_text(encoding="utf-8")
    except OSError as exc:
        errores = [{"ruta": "", "codigo": "archivo_no_leible", "mensaje": f"No se puede leer el archivo: {exc}"}]
        print(json.dumps(errores, ensure_ascii=False, indent=2))
        return 1

    try:
        descripcion = json.loads(contenido)
    except json.JSONDecodeError as exc:
        errores = [{"ruta": "", "codigo": "json_invalido", "mensaje": f"JSON no válido: {exc}"}]
        print(json.dumps(errores, ensure_ascii=False, indent=2))
        return 1

    errores = validar(descripcion, args.schema)
    print(json.dumps(errores, ensure_ascii=False, indent=2))
    return 0 if not errores else 1


if __name__ == "__main__":
    sys.exit(main())
