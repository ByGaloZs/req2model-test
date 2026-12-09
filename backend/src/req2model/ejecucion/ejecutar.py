"""Ejecución con pytest de las pruebas de una corrida. **Sin IA.**"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .corridas import CORRECTO, VARIANTE, escribir_json, leer_json
from .plugin import ERROR


class SinPruebas(FileNotFoundError):
    """La corrida no tiene ``pruebas/test_*.py``: falta transformarla."""


@dataclass
class Ejecucion:
    variante: str
    resultados: list[dict]
    archivo: Path
    registro: str
    """Salida de pytest, para mostrarla o depurar. No se guarda en la corrida."""


# Con este valor en el entorno, la ejecución restablece el simulador antes de cada prueba.
# Lo pone el comando único (docker-compose.yml); en local se activa con --restablecer.
VARIABLE_RESTABLECER = "REQ2MODEL_RESTABLECER"


def restablecer_por_defecto() -> bool:
    return os.environ.get(VARIABLE_RESTABLECER) == "1"


def dispositivo_de(carpeta: Path) -> str:
    """El dispositivo de la corrida según su ``meta.json``; el enchufe si no lo dice."""
    meta = Path(carpeta) / "meta.json"
    return (leer_json(meta).get("dispositivo") if meta.is_file() else None) or "enchufe"


def ejecutar(
    carpeta: Path,
    variante: str = CORRECTO,
    entorno: Mapping[str, str] | None = None,
    restablecer: bool | None = None,
) -> Ejecucion:
    """Ejecuta ``<carpeta>/pruebas/`` y escribe ``<carpeta>/resultados/<variante>.json``.

    Con ``restablecer`` (por defecto, si ``REQ2MODEL_RESTABLECER=1``), el plugin devuelve el
    simulador del dispositivo de la corrida (``meta.json``) a su estado de arranque antes de
    cada prueba.

    No arranca ni reinicia el simulador: las pruebas hablan con el bróker que diga el
    entorno (``MQTT_HOST``…) y ``variante`` solo pone nombre al archivo de resultados.
    Que una prueba falle o que el archivo de pruebas no cargue no es un error de esta
    función: queda apuntado en los resultados.
    """
    if not VARIANTE.fullmatch(variante):
        raise ValueError(f"variante no válida: {variante!r} (se espera 'correcto' o 'E01'…)")
    carpeta = Path(carpeta)
    pruebas = carpeta / "pruebas"
    archivos = sorted(pruebas.glob("test_*.py")) if pruebas.is_dir() else []
    if not archivos:
        raise SinPruebas(f"la corrida {carpeta.name} no tiene pruebas/test_*.py")

    with tempfile.TemporaryDirectory() as temporal:
        # Un pytest.ini vacío aísla la ejecución de la configuración de pytest del backend.
        ini = Path(temporal) / "pytest.ini"
        ini.write_text("[pytest]\n", encoding="utf-8")
        salida = Path(temporal) / "resultados.json"
        orden = [
            sys.executable, "-m", "pytest", str(pruebas),
            "-c", str(ini), "--rootdir", str(pruebas), "--confcutdir", str(pruebas),
            "-p", "req2model.ejecucion.plugin", "--resultados", str(salida),
            "-p", "no:cacheprovider", "-q", "--no-header",
        ]  # fmt: skip
        if restablecer_por_defecto() if restablecer is None else restablecer:
            orden += ["--restablecer-simulador", "--dispositivo", dispositivo_de(carpeta)]
        # Sin .pyc ni caché: la corrida guardada solo recibe su archivo de resultados.
        proceso = subprocess.run(
            orden,
            capture_output=True,
            text=True,
            check=False,  # que fallen pruebas es un resultado, no un error
            env={**os.environ, **(entorno or {}), "PYTHONDONTWRITEBYTECODE": "1"},
        )
        registro = proceso.stdout + proceso.stderr
        if salida.is_file():
            resultados = leer_json(salida)
        else:
            # pytest no llegó a terminar la sesión: se apunta como pruebas que no cargan.
            resultados = [{"prueba": a.name, "verifica": None, "resultado": ERROR} for a in archivos]

    archivo = carpeta / "resultados" / f"{variante}.json"
    escribir_json(archivo, resultados)
    return Ejecucion(variante, resultados, archivo, registro)
