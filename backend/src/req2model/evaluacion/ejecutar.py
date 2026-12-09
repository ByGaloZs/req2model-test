"""Ejecuta las pruebas de cada corrida contra cada variante del simulador. **Sin IA.**

Una variante es el simulador ``correcto`` o uno de los errores inyectados que documenta
``simuladores/<dispositivo>/errores.md``. Para cada variante se reinicia el simulador con
``docker compose`` y su variable de errores (``ENCHUFE_ERRORES=E03``) y se ejecutan las
pruebas de todas las corridas, que dejan ``salidas/<corrida>/resultados/<variante>.json``
(spec ``evaluacion-hipotesis``). Con esos archivos se calculan después las métricas.

Se lanza desde el repositorio, con Docker en marcha: reinicia contenedores y las pruebas
hablan con el bróker que Compose publica en ``localhost``.
"""

from __future__ import annotations

import os
import re
import subprocess
from collections import Counter
from collections.abc import Callable, Sequence
from pathlib import Path

from ..ejecucion.corridas import CORRECTO, leer_json, listar
from ..ejecucion.ejecutar import SinPruebas, ejecutar
from ..ejecucion.flujo import ErrorDeTransformacion, transformar
from ..ejecucion.informe import generar

# Fila de la tabla de errores.md: | `E01` | requisito que incumple | comportamiento |
_FILA_DE_ERROR = re.compile(r"^\|\s*`(E\d{2})`\s*\|", re.MULTILINE)
# Segundos que se espera a que el simulador reiniciado esté sano.
ESPERA_REINICIO_S = 60
# Perfil de Compose de los simuladores que el comando único no arranca (la cerradura).
PERFIL = "evaluacion"


class ErrorDeEvaluacion(RuntimeError):
    """La evaluación no se puede hacer o se ha interrumpido: faltan datos o falla Docker."""


def errores_de(raiz: Path, dispositivo: str) -> list[str]:
    """Identificadores de los errores inyectados de ``simuladores/<dispositivo>/errores.md``."""
    archivo = Path(raiz) / "simuladores" / dispositivo / "errores.md"
    if not archivo.is_file():
        raise ErrorDeEvaluacion(f"no existe {archivo}: ahí se documentan los errores inyectados")
    errores = list(dict.fromkeys(_FILA_DE_ERROR.findall(archivo.read_text(encoding="utf-8"))))
    if not errores:
        raise ErrorDeEvaluacion(f"{archivo} no tiene ninguna fila de error (| `E01` | … |)")
    return errores


def variantes_de(raiz: Path, dispositivo: str) -> list[str]:
    """``correcto`` y, detrás, cada error inyectado del dispositivo."""
    return [CORRECTO, *errores_de(raiz, dispositivo)]


def corridas_de(raiz: Path, dispositivo: str) -> list[Path]:
    """Corridas guardadas del dispositivo, de las dos ramas."""
    return [c for c in listar(raiz) if leer_json(c / "meta.json").get("dispositivo") == dispositivo]


def reiniciar(raiz: Path, dispositivo: str, variante: str, lanzar: Callable = subprocess.run) -> None:
    """Deja en marcha el simulador del dispositivo con la variante pedida y espera a que esté sano.

    El servicio de Compose se llama como el dispositivo y su variable de errores es
    ``<DISPOSITIVO>_ERRORES`` (``ENCHUFE_ERRORES``, ``CERRADURA_ERRORES``); vacía, es el
    simulador correcto. Compose recrea el contenedor cuando la variable cambia, así que cada
    variante empieza con un simulador recién arrancado. El perfil ``evaluacion`` hace falta
    para la cerradura y no cambia nada en el enchufe: solo se arranca el servicio pedido.
    """
    entorno = {**os.environ, f"{dispositivo.upper()}_ERRORES": "" if variante == CORRECTO else variante}
    orden = ["docker", "compose", "--profile", PERFIL, "up", "-d", "--build", "--wait"]
    orden += ["--wait-timeout", str(ESPERA_REINICIO_S), dispositivo]
    try:
        lanzar(orden, cwd=raiz, env=entorno, check=True)
    except (OSError, subprocess.CalledProcessError) as e:
        raise ErrorDeEvaluacion(f"no se ha podido arrancar el simulador {dispositivo} con la variante {variante}: {e}") from e


def _con_pruebas(carpetas: Sequence[Path], raiz: Path, avisar: Callable[[str], None]) -> list[Path]:
    """Quita las corridas que no se pueden ejecutar; antes, transforma las de la herramienta sin pruebas."""
    listas = []
    for carpeta in carpetas:
        if not any((carpeta / "pruebas").glob("test_*.py")):
            try:
                transformar(carpeta, raiz)
            except ErrorDeTransformacion as e:
                avisar(f"{carpeta.name}: se omite, {e}")
                continue
        if any((carpeta / "pruebas").glob("test_*.py")):
            listas.append(carpeta)
        else:
            avisar(f"{carpeta.name}: se omite, no tiene pruebas/test_*.py")
    return listas


def evaluar(
    raiz: Path,
    dispositivo: str = "enchufe",
    *,
    variantes: Sequence[str] | None = None,
    corridas: Sequence[str] | None = None,
    rehacer: bool = False,
    lanzar: Callable | None = None,
    ejecutar_pruebas: Callable | None = None,
    avisar: Callable[[str], None] = print,
) -> int:
    """Ejecuta cada corrida del dispositivo contra cada variante y devuelve cuántos resultados ha escrito.

    Recorre primero las variantes y dentro las corridas, para reiniciar el simulador una
    sola vez por variante. Lo que ya tiene su ``resultados/<variante>.json`` no se repite
    (salvo con ``rehacer``), así que una evaluación interrumpida se puede retomar. Con la
    variante ``correcto`` se genera además el ``informe.json`` de la corrida. Al terminar,
    aunque sea por un error, vuelve a dejar el simulador correcto.

    ``lanzar`` (por defecto ``subprocess.run``) y ``ejecutar_pruebas`` (por defecto la
    ejecución de ``informe-web``) se pueden sustituir por dobles en las pruebas.
    """
    raiz = Path(raiz)
    lanzar = lanzar or subprocess.run
    ejecutar_pruebas = ejecutar_pruebas or ejecutar
    variantes = list(variantes or variantes_de(raiz, dispositivo))
    carpetas = corridas_de(raiz, dispositivo)
    if corridas is not None:
        desconocidas = sorted(set(corridas) - {c.name for c in carpetas})
        if desconocidas:
            raise ErrorDeEvaluacion(f"no hay corridas de {dispositivo} con estos nombres: {', '.join(desconocidas)}")
        carpetas = [c for c in carpetas if c.name in corridas]
    if not carpetas:
        raise ErrorDeEvaluacion(f"no hay corridas de {dispositivo} en {raiz / 'salidas'}")
    carpetas = _con_pruebas(carpetas, raiz, avisar)

    escritos = 0
    en_marcha = CORRECTO  # variante con la que se ha dejado el simulador
    try:
        for variante in variantes:
            pendientes = [c for c in carpetas if rehacer or not (c / "resultados" / f"{variante}.json").is_file()]
            if not pendientes:
                avisar(f"[{variante}] ya estaba hecha en las {len(carpetas)} corridas")
                continue
            avisar(f"[{variante}] reiniciando el simulador {dispositivo}; {len(pendientes)} corridas por ejecutar")
            en_marcha = variante
            reiniciar(raiz, dispositivo, variante, lanzar)
            for carpeta in pendientes:
                try:
                    # Cada prueba empieza con el simulador en su estado de arranque.
                    ejecucion = ejecutar_pruebas(carpeta, variante, restablecer=True)
                except SinPruebas as e:
                    avisar(f"[{variante}] {carpeta.name}: error: {e}")
                    continue
                escritos += 1
                if variante == CORRECTO:
                    generar(carpeta, raiz)
                cuenta = Counter(r["resultado"] for r in ejecucion.resultados)
                avisar(f"[{variante}] {carpeta.name}: " + ", ".join(f"{cuenta[r]} {r}" for r in ("pasa", "falla", "error")))
    finally:
        if en_marcha != CORRECTO:
            try:
                reiniciar(raiz, dispositivo, CORRECTO, lanzar)
            except ErrorDeEvaluacion as e:
                avisar(f"aviso: {e}")
    return escritos
