"""Comprueba la configuración del Copilot SDK sin llamar al LLM (tarea 1.1).

    python -m req2model.generacion.comprobar_sdk [--modelo M]

Abre una sesión con ``submit_model`` y otra sin herramientas (la de la referencia) e
imprime las herramientas que el runtime ofrece al modelo en cada una. Debe salir solo
``submit_model`` en la primera y ninguna en la segunda. Necesita credenciales de Copilot.
"""

from __future__ import annotations

import argparse
import sys

from .cliente import SinCredenciales
from .generar import submit_model


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m req2model.generacion.comprobar_sdk")
    p.add_argument("--modelo", default=None)
    args = p.parse_args(argv)

    from .copilot_sdk import MODELO_POR_DEFECTO, ClienteCopilot

    try:
        cliente = ClienteCopilot(args.modelo or MODELO_POR_DEFECTO)
    except SinCredenciales as e:
        print(f"Sin credenciales de Copilot: {e}", file=sys.stderr)
        return 2
    try:
        herramienta = cliente.herramientas_de_sesion("comprobación", [submit_model(lambda _d: [], [])])
        referencia = cliente.herramientas_de_sesion("comprobación", [])
    finally:
        cliente.cerrar()
    print(f"rama herramienta: {herramienta}")
    print(f"rama referencia:  {referencia}")
    correcto = herramienta == ["submit_model"] and referencia == []
    print("OK" if correcto else "ERROR: la sesión tiene herramientas de más")
    return 0 if correcto else 1


if __name__ == "__main__":
    sys.exit(main())
