"""Orden ``python -m req2model.generacion``: lanza corridas de una de las dos ramas.

    python -m req2model.generacion --dispositivo enchufe --rama herramienta \\
        [--repeticiones N] [--modelo M] [--max-intentos K]

Lee ``entradas/<dispositivo>/`` y escribe una corrida por repetición en ``salidas/``.
Necesita una sesión de GitHub Copilot; sin ella termina con error sin crear nada, y el
resto del pipeline sigue funcionando con las corridas ya guardadas.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from .cliente import ClienteLLM, SinCredenciales
from .corrida import guardar
from .generar import COMPLETO, MAX_INTENTOS, SOLO_SCHEMA, Entradas, generar_herramienta, generar_referencia
from .validador_schema import Validador, validador_de_schema

MENSAJE_SIN_CREDENCIALES = (
    "La generación necesita credenciales de GitHub Copilot ({motivo}). "
    "No se ha creado ninguna corrida. El resto del pipeline puede usar las salidas "
    "guardadas en salidas/ sin credenciales."
)


def raiz_por_defecto() -> Path:
    return Path(os.environ.get("REQ2MODEL_RAIZ", Path(__file__).resolve().parents[4]))


def validador_por_defecto(schema: Path) -> tuple[Validador, str]:
    """El validador real si ya está en el paquete; si no, el doble que solo aplica el schema.

    Devuelve también su tipo (``completo`` o ``solo_schema``), que se guarda en ``meta.json``.
    """
    try:
        from req2model.validacion import validar  # type: ignore[attr-defined]
    except ImportError:
        return validador_de_schema(schema), SOLO_SCHEMA
    return validar, COMPLETO


def crear_cliente_copilot(modelo: str) -> ClienteLLM:
    from .copilot_sdk import ClienteCopilot

    return ClienteCopilot(modelo)


def modelos_de_la_herramienta(salidas: Path, dispositivo: str) -> set[str]:
    modelos = set()
    for meta in salidas.glob(f"*-{dispositivo}-herramienta-*/meta.json"):
        try:
            modelos.add(json.loads(meta.read_text(encoding="utf-8"))["llm"]["modelo"])
        except (OSError, KeyError, ValueError):
            continue
    return modelos


def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="python -m req2model.generacion", description=__doc__.split("\n\n")[0])
    p.add_argument("--dispositivo", required=True, help="carpeta de entradas/, por ejemplo enchufe")
    p.add_argument("--rama", required=True, choices=["herramienta", "referencia"])
    p.add_argument("--repeticiones", type=int, default=1)
    p.add_argument("--modelo", default=None, help="modelo del LLM (por defecto el del cliente Copilot)")
    p.add_argument("--max-intentos", type=int, default=MAX_INTENTOS)
    p.add_argument("--raiz", type=Path, default=None, help="raíz del repositorio")
    p.add_argument("--salidas", type=Path, default=None, help="carpeta de corridas (por defecto <raiz>/salidas)")
    args = p.parse_args(argv)
    if args.repeticiones < 1 or args.max_intentos < 1:
        p.error("--repeticiones y --max-intentos deben ser al menos 1")
    return args


def main(argv: list[str] | None = None, crear_cliente: Callable[[str], ClienteLLM] | None = None) -> int:
    args = _argumentos(argv)
    raiz = (args.raiz or raiz_por_defecto()).resolve()
    salidas = (args.salidas or raiz / "salidas").resolve()
    carpeta = raiz / "entradas" / args.dispositivo
    entradas = Entradas(args.dispositivo, carpeta / "requisitos.json", carpeta / "contexto.md", raiz)
    for ruta in (entradas.requisitos, entradas.contexto):
        if not ruta.is_file():
            print(f"error: no existe {ruta}", file=sys.stderr)
            return 1

    if args.modelo is None:
        from .copilot_sdk import MODELO_POR_DEFECTO

        args.modelo = MODELO_POR_DEFECTO

    aviso = None
    if args.rama == "referencia":
        modelos = modelos_de_la_herramienta(salidas, args.dispositivo)
        if modelos and args.modelo not in modelos:
            aviso = {"modelo_referencia": args.modelo, "modelos_herramienta": sorted(modelos)}
            print(
                f"aviso: la referencia usa el modelo {args.modelo!r} y las corridas de la herramienta "
                f"de {args.dispositivo} usan {sorted(modelos)}; la comparación no sería justa.",
                file=sys.stderr,
            )

    try:
        cliente = (crear_cliente or crear_cliente_copilot)(args.modelo)
    except SinCredenciales as e:
        print(MENSAJE_SIN_CREDENCIALES.format(motivo=e), file=sys.stderr)
        return 2

    schema = raiz / "schemas" / "descripcion.schema.json"
    fecha = datetime.now().astimezone()
    try:
        for n in range(1, args.repeticiones + 1):
            if args.rama == "herramienta":
                validar, tipo = validador_por_defecto(schema)
                corrida = generar_herramienta(
                    cliente, validar, entradas, schema, fecha, n, args.max_intentos, tipo
                )
            else:
                corrida = generar_referencia(cliente, entradas, fecha, n)
                if aviso:
                    corrida.extra["aviso_modelo"] = aviso
            carpeta_corrida = guardar(corrida, salidas, cliente.datos())
            estado = "" if corrida.valida is None else (" válida" if corrida.valida else " NO válida")
            print(f"{carpeta_corrida.name}: {corrida.intentos} intento(s){estado}")
    finally:
        cliente.cerrar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
