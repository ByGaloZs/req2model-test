"""Orden ``python -m req2model.ejecucion``: ejecuta las pruebas de una corrida guardada.

    python -m req2model.ejecucion <corrida> [--variante correcto|E0N] [--raiz RAIZ]

Ejecuta con pytest ``salidas/<corrida>/pruebas/`` contra el bróker y el simulador del
entorno y escribe ``salidas/<corrida>/resultados/<variante>.json``. No arranca ni
reinicia el simulador: ``--variante`` solo dice contra cuál se está ejecutando.

Con la variante ``correcto`` genera además ``salidas/<corrida>/informe.json``, con el
veredicto de cada requisito y la cobertura.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from .corridas import CORRECTO, VARIANTE, CorridaNoEncontrada, carpeta_de, raiz_por_defecto
from .ejecutar import SinPruebas, ejecutar
from .informe import generar


def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="python -m req2model.ejecucion", description=__doc__.split("\n\n")[0])
    p.add_argument("corrida", help="nombre de la carpeta de salidas/, por ejemplo 20261206-1030-enchufe-herramienta-1")
    p.add_argument("--variante", default=CORRECTO, help="variante del simulador: correcto (por defecto) o E01, E02…")
    p.add_argument("--raiz", type=Path, default=None, help="raíz de datos (por defecto REQ2MODEL_RAIZ o el repositorio)")
    args = p.parse_args(argv)
    if not VARIANTE.fullmatch(args.variante):
        p.error("--variante debe ser 'correcto' o un error como E01")
    return args


def main(argv: list[str] | None = None) -> int:
    args = _argumentos(argv)
    raiz = (args.raiz or raiz_por_defecto()).resolve()
    try:
        carpeta = carpeta_de(args.corrida, raiz)
        ejecucion = ejecutar(carpeta, args.variante)
    except (CorridaNoEncontrada, SinPruebas) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    print(ejecucion.registro, end="")
    cuenta = Counter(r["resultado"] for r in ejecucion.resultados)
    resumen = ", ".join(f"{cuenta[r]} {r}" for r in ("pasa", "falla", "error") if cuenta[r]) or "sin pruebas"
    print(f"{args.corrida} [{args.variante}]: {resumen} -> {ejecucion.archivo}")

    if args.variante == CORRECTO:
        try:
            informe = generar(carpeta, raiz)
        except (OSError, ValueError, KeyError) as e:
            print(f"error: no se ha podido generar el informe: {e}", file=sys.stderr)
            return 1
        cobertura = informe["cobertura"]
        veredictos = ", ".join(f"{cobertura[v]['numero']} {v}" for v in ("cumple", "falla", "sin_prueba"))
        print(
            f"informe: {cobertura['requisitos']} requisitos ({veredictos}); "
            f"con prueba: {cobertura['con_prueba']['porcentaje']} % -> {carpeta / 'informe.json'}"
        )
    # Que una prueba falle es un resultado, no un fallo de la orden.
    return 0


if __name__ == "__main__":
    sys.exit(main())
