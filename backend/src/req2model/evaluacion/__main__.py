"""Orden ``python -m req2model.evaluacion``.

    python -m req2model.evaluacion ejecutar [--dispositivo enchufe] [--variante E03 ...]
                                            [--corrida NOMBRE ...] [--rehacer] [--raiz RAIZ]
    python -m req2model.evaluacion calcular [--dispositivo enchufe] [--raiz RAIZ]
                                            [--salida-json RUTA] [--salida-md RUTA]

``ejecutar`` lanza las pruebas de cada corrida guardada contra el simulador correcto y
contra cada error inyectado, reiniciando el simulador con ``docker compose``.
``calcular`` calcula de forma reproducible las métricas de evaluación y decide sobre la
hipótesis, escribiendo ``evaluacion/resultados.json`` y ``docs/resultados.md``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ..ejecucion.corridas import VARIANTE, raiz_por_defecto
from .ejecutar import ErrorDeEvaluacion, evaluar
from .metricas import calcular_y_guardar


def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="python -m req2model.evaluacion", description="Evaluación de la hipótesis.")
    ordenes = p.add_subparsers(dest="orden", required=True, metavar="orden")

    e = ordenes.add_parser(
        "ejecutar", help="ejecuta las pruebas de cada corrida contra el simulador correcto y cada error inyectado"
    )
    e.add_argument("--dispositivo", default="enchufe", help="dispositivo que se evalúa (por defecto, enchufe)")
    e.add_argument(
        "--variante",
        action="append",
        metavar="VARIANTE",
        help="solo esta variante (correcto, E01…); se puede repetir. Por defecto, correcto y todos los errores",
    )
    e.add_argument(
        "--corrida", action="append", metavar="NOMBRE", help="solo esta corrida; se puede repetir. Por defecto, todas"
    )
    e.add_argument("--rehacer", action="store_true", help="repite también lo que ya tiene su archivo de resultados")
    e.add_argument(
        "--raiz", type=Path, default=None, help="raíz del repositorio (por defecto REQ2MODEL_RAIZ o el repositorio)"
    )

    c = ordenes.add_parser(
        "calcular", help="calcula las métricas de evaluación y genera resultados.json y docs/resultados.md"
    )
    c.add_argument("--dispositivo", default="enchufe", help="dispositivo que se evalúa (por defecto, enchufe)")
    c.add_argument(
        "--raiz", type=Path, default=None, help="raíz del repositorio (por defecto REQ2MODEL_RAIZ o el repositorio)"
    )
    c.add_argument("--salida-json", type=Path, default=None, help="ruta alternativa para resultados.json")
    c.add_argument("--salida-md", type=Path, default=None, help="ruta alternativa para docs/resultados.md")

    args = p.parse_args(argv)
    if args.orden == "ejecutar":
        for variante in args.variante or []:
            if not VARIANTE.fullmatch(variante):
                e.error(f"--variante debe ser 'correcto' o un error como E01, no {variante!r}")
    return args


def main(argv: list[str] | None = None) -> int:
    args = _argumentos(argv)
    raiz = (args.raiz or raiz_por_defecto()).resolve()
    try:
        if args.orden == "ejecutar":
            escritos = evaluar(
                raiz, args.dispositivo, variantes=args.variante, corridas=args.corrida, rehacer=args.rehacer
            )
            print(f"evaluación: {escritos} archivos de resultados escritos en {raiz / 'salidas'}")
        else:
            res = calcular_y_guardar(
                raiz, args.dispositivo, salida_json=args.salida_json, salida_md=args.salida_md
            )
            dec = res["decision"]
            if args.dispositivo == "enchufe":
                print(
                    f"evaluación ({args.dispositivo}): {dec['veredicto']} "
                    f"(diferencia detección: {dec['diferencia_deteccion_pp']:+.1f} pp)"
                )
            else:
                media_h = res["ramas"]["herramienta"]["deteccion_errores"]["media"]
                media_r = res["ramas"]["referencia"]["deteccion_errores"]["media"]
                print(
                    f"evaluación ({args.dispositivo}): detección herramienta {media_h:.1f} % "
                    f"vs referencia {media_r:.1f} % "
                    f"(diferencia: {dec['diferencia_deteccion_pp']:+.1f} pp; la hipótesis se decide solo con el enchufe)"
                )
    except ErrorDeEvaluacion as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
