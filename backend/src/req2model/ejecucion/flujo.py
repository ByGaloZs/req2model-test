"""Flujo sobre una corrida guardada: transformar, ejecutar e informar. **Sin IA.**

No necesita credenciales de Copilot: parte de lo que el LLM ya dejó guardado en la
corrida. Lo usan la API (``POST /api/corridas/{corrida}/ejecutar``) y el comando único.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from .corridas import CORRECTO, leer_json, listar
from .ejecutar import ejecutar
from .informe import generar

TRANSFORMACION, EJECUCION, INFORME = "transformacion", "ejecucion", "informe"
PASOS = (TRANSFORMACION, EJECUCION, INFORME)


class ErrorDeTransformacion(RuntimeError):
    """La orden de transformación terminó con error (por ejemplo, la descripción no es válida)."""


def hay_transformacion() -> bool:
    """Si la orden ``python -m req2model.transformacion`` ya está en el paquete."""
    return importlib.util.find_spec("req2model.transformacion.__main__") is not None


def transformar(carpeta: Path, raiz: Path) -> bool:
    """Regenera ``modelo.sysml`` y ``pruebas/`` de una corrida de la herramienta.

    Devuelve ``False`` sin hacer nada si la corrida es de la referencia (su modelo y sus
    pruebas los escribió la IA) o si la transformación todavía no está en el paquete; en
    ese caso se usan el modelo y las pruebas que ya tenga la corrida.
    """
    carpeta = Path(carpeta)
    if leer_json(carpeta / "meta.json")["rama"] != "herramienta" or not hay_transformacion():
        return False
    # Una corrida de salidas/ se pasa por su nombre; una de fuera (la demo), por su ruta.
    en_salidas = carpeta.resolve().parent == (Path(raiz) / "salidas").resolve()
    proceso = subprocess.run(
        [sys.executable, "-m", "req2model.transformacion", carpeta.name if en_salidas else str(carpeta)],
        capture_output=True,
        text=True,
        check=False,  # el código de salida se comprueba abajo, con el mensaje de la orden
        env={**os.environ, "REQ2MODEL_RAIZ": str(raiz)},
    )
    if proceso.returncode != 0:
        detalle = (proceso.stderr or proceso.stdout).strip()
        raise ErrorDeTransformacion(f"la transformación de {carpeta.name} ha fallado: {detalle}")
    return True


def flujo(carpeta: Path, raiz: Path, al_empezar: Callable[[str], None] = lambda paso: None) -> dict:
    """Transforma, ejecuta contra la variante ``correcto`` e informa. Devuelve el informe.

    ``al_empezar`` recibe el nombre de cada paso justo antes de empezarlo.
    """
    al_empezar(TRANSFORMACION)
    transformar(carpeta, raiz)
    al_empezar(EJECUCION)
    ejecutar(carpeta, CORRECTO)
    al_empezar(INFORME)
    return generar(carpeta, raiz)


def pendientes(raiz: Path) -> list[Path]:
    """Corridas guardadas de la rama herramienta que todavía no tienen ``informe.json``.

    Son las que el comando único transforma, ejecuta e informa al levantar el sistema.
    """
    return [
        carpeta
        for carpeta in listar(raiz)
        if leer_json(carpeta / "meta.json").get("rama") == "herramienta" and not (carpeta / "informe.json").is_file()
    ]
