"""Comprueba la configuración del Copilot SDK sin llamar al LLM (tarea 1.1).

    python -m req2model.generacion.comprobar_sdk [--modelo M]
    python -m req2model.generacion.comprobar_sdk --modelos

Sin opciones, abre una sesión con ``submit_model`` y otra sin herramientas (la de la
referencia) e imprime las herramientas que el runtime ofrece al modelo en cada una. Debe
salir solo ``submit_model`` en la primera y ninguna en la segunda.

Con ``--modelos``, lista los modelos disponibles para la cuenta con su identificador
(el valor de ``--modelo``), si admiten herramientas, la política de la cuenta y el
precio por millón de tokens de entrada y de salida, para elegir el modelo de las corridas.

Ninguna de las dos envía mensajes al LLM. Necesitan credenciales de Copilot.
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

from .cliente import SinCredenciales
from .generar import submit_model


def _si_no(valor: Any) -> str:
    return "?" if valor is None else ("sí" if valor else "no")


def _precio(valor: Any) -> str:
    return "?" if valor is None else f"{valor:g}"


def tabla_modelos(filas: list[dict[str, Any]]) -> str:
    cabecera = ("id (--modelo)", "nombre", "herramientas", "política", "entrada/1M", "salida/1M", "utilizable")
    datos = [
        (
            f["id"],
            f["nombre"],
            _si_no(f["herramientas"]),
            f["politica"] or "?",
            _precio(f["precio_entrada"]),
            _precio(f["precio_salida"]),
            _si_no(f["utilizable"]),
        )
        for f in filas
    ]
    anchos = [max(len(str(c)) for c in col) for col in zip(cabecera, *datos)]
    lineas = ["  ".join(str(c).ljust(a) for c, a in zip(fila, anchos)).rstrip() for fila in (cabecera, *datos)]
    lineas.insert(1, "  ".join("-" * a for a in anchos))
    return "\n".join(lineas)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m req2model.generacion.comprobar_sdk")
    p.add_argument("--modelo", default=None)
    p.add_argument("--modelos", action="store_true", help="lista los modelos de la cuenta y termina")
    args = p.parse_args(argv)

    from .copilot_sdk import MODELO_POR_DEFECTO, ClienteCopilot

    try:
        cliente = ClienteCopilot(args.modelo or MODELO_POR_DEFECTO, comprobar_modelo=not args.modelos)
    except SinCredenciales as e:
        print(f"No se puede usar Copilot: {e}", file=sys.stderr)
        return 2
    try:
        if args.modelos:
            cuenta = cliente.cuenta
            print(f"cuenta: {cuenta['login'] or '?'}  credencial: {cuenta['tipo'] or '?'}  host: {cuenta['host'] or '?'}\n")
            filas = cliente.modelos
            if not filas:
                print(
                    "Copilot no devuelve ningún modelo para esta cuenta y este token. Comprueba que la "
                    "cuenta de arriba es la que tiene Copilot y que el token tiene el permiso "
                    "'Copilot Requests'."
                )
                return 1
            print(tabla_modelos(filas))
            print(
                "\nutilizable = admite herramientas, la cuenta no lo desactiva y no es 'auto'. "
                "Usa el mismo modelo en todas las corridas."
            )
            return 0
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
