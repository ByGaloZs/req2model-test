"""Orden ``python -m req2model.ejecucion``: ejecuta las pruebas de una corrida guardada.

    python -m req2model.ejecucion <corrida> [--variante correcto|E0N] [--raiz RAIZ]
    python -m req2model.ejecucion --pendientes [--raiz RAIZ]

Ejecuta con pytest ``salidas/<corrida>/pruebas/`` contra el bróker y el simulador del
entorno y escribe ``salidas/<corrida>/resultados/<variante>.json``. No arranca ni
reinicia el simulador: ``--variante`` solo dice contra cuál se está ejecutando.

Con la variante ``correcto`` genera además ``salidas/<corrida>/informe.json``, con el
veredicto de cada requisito y la cobertura.

``--pendientes`` es lo que lanza el comando único (servicio ``flujo`` de Docker Compose):
transforma, ejecuta contra la variante ``correcto`` e informa cada corrida de la rama
herramienta que todavía no tenga ``informe.json``. No necesita credenciales de Copilot.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from .corridas import CORRECTO, VARIANTE, CorridaNoEncontrada, carpeta_de, raiz_por_defecto
from .ejecutar import SinPruebas, ejecutar
from .flujo import ErrorDeTransformacion, flujo, pendientes
from .informe import generar


def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="python -m req2model.ejecucion", description=__doc__.split("\n\n")[0])
    p.add_argument(
        "corrida", nargs="?", help="nombre de la carpeta de salidas/, por ejemplo 20261206-1030-enchufe-herramienta-1"
    )
    p.add_argument("--variante", default=CORRECTO, help="variante del simulador: correcto (por defecto) o E01, E02…")
    p.add_argument(
        "--pendientes",
        action="store_true",
        help="en lugar de una corrida: transforma, ejecuta e informa las de la herramienta que no tienen informe",
    )
    p.add_argument("--raiz", type=Path, default=None, help="raíz de datos (por defecto REQ2MODEL_RAIZ o el repositorio)")
    p.add_argument(
        "--restablecer",
        action="store_true",
        help="restablece el simulador antes de cada prueba (por defecto, si REQ2MODEL_RESTABLECER=1)",
    )
    args = p.parse_args(argv)
    if not VARIANTE.fullmatch(args.variante):
        p.error("--variante debe ser 'correcto' o un error como E01")
    if args.pendientes and (args.corrida or args.variante != CORRECTO):
        p.error("--pendientes no admite una corrida ni --variante: siempre ejecuta contra 'correcto'")
    if not args.pendientes and not args.corrida:
        p.error("indica una corrida o --pendientes")
    return args


def _veredictos(informe: dict) -> str:
    cobertura = informe["cobertura"]
    veredictos = ", ".join(f"{cobertura[v]['numero']} {v}" for v in ("cumple", "falla", "sin_prueba"))
    return f"{cobertura['requisitos']} requisitos ({veredictos}); con prueba: {cobertura['con_prueba']['porcentaje']} %"


def _pendientes(raiz: Path) -> int:
    carpetas = pendientes(raiz)
    if not carpetas:
        print(f"flujo: no hay corridas de la herramienta sin informe en {raiz / 'salidas'}")
        return 0
    con_informe = 0
    for carpeta in carpetas:
        try:
            informe = flujo(carpeta, raiz)
        except (ErrorDeTransformacion, SinPruebas, OSError, ValueError, KeyError) as e:
            print(f"{carpeta.name}: error: {e}", file=sys.stderr)
            continue
        con_informe += 1
        print(f"{carpeta.name}: {_veredictos(informe)}")
    print(f"flujo: {con_informe} de {len(carpetas)} corridas pendientes ya tienen informe")
    # Una corrida que no se puede transformar o ejecutar (por ejemplo, una descripción que
    # no llegó a ser válida) queda sin informe, pero no impide levantar el resto del sistema.
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _argumentos(argv)
    raiz = (args.raiz or raiz_por_defecto()).resolve()
    if args.pendientes:
        return _pendientes(raiz)
    try:
        carpeta = carpeta_de(args.corrida, raiz)
        ejecucion = ejecutar(carpeta, args.variante, restablecer=args.restablecer or None)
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
        print(f"informe: {_veredictos(informe)} -> {carpeta / 'informe.json'}")
    # Que una prueba falle es un resultado, no un fallo de la orden.
    return 0


if __name__ == "__main__":
    sys.exit(main())
