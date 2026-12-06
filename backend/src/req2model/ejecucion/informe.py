"""Informe de una corrida: veredicto de cada requisito y cobertura. **Sin IA.**

El veredicto sale solo de ``resultados/correcto.json``, es decir, de haber ejecutado
las pruebas. El modelo y las pruebas solo aportan los nombres para la trazabilidad.
"""

from __future__ import annotations

import re
from pathlib import Path

from .corridas import CORRECTO, escribir_json, leer_json
from .plugin import PASA

CUMPLE, FALLA, SIN_PRUEBA = "cumple", "falla", "sin_prueba"

_COMENTARIO = re.compile(r"/\*.*?\*/|//[^\n]*", re.DOTALL)
_DEFINICION = re.compile(r"\b([a-z]+)\s+def\s+([A-Za-z_]\w*)")
_VERIFY = re.compile(r"\bverify\b([^;{}]*)")
_NOMBRE = re.compile(r"[A-Za-z_]\w*")


class SinEjecutar(FileNotFoundError):
    """La corrida no tiene ``resultados/correcto.json``: todavía no se ha ejecutado."""


def veredicto(resultados: list[str]) -> str:
    """``cumple`` si hay pruebas y todas pasan, ``falla`` si alguna falla o da error, ``sin_prueba`` si no hay."""
    if not resultados:
        return SIN_PRUEBA
    return CUMPLE if all(r == PASA for r in resultados) else FALLA


def elementos_del_modelo(modelo: str) -> tuple[set[str], set[str], dict[str, str]]:
    """Lee los nombres trazables de un modelo SysML v2 en notación textual.

    Devuelve los nombres de ``requirement def``, los de ``verification def`` y, para
    cada requisito, la primera ``verification def`` que hace ``verify`` de él.
    """
    texto = _COMENTARIO.sub(" ", modelo)
    definiciones = list(_DEFINICION.finditer(texto))
    requisitos = {d.group(2) for d in definiciones if d.group(1) == "requirement"}
    verificaciones: set[str] = set()
    verifica: dict[str, str] = {}
    for n, definicion in enumerate(definiciones):
        if definicion.group(1) != "verification":
            continue
        verificaciones.add(definicion.group(2))
        # El cuerpo de la verificación llega hasta la siguiente definición del modelo.
        fin = definiciones[n + 1].start() if n + 1 < len(definiciones) else len(texto)
        for objetivo in _VERIFY.finditer(texto, definicion.end(), fin):
            for nombre in _NOMBRE.findall(objetivo.group(1)):
                if nombre in requisitos:
                    verifica.setdefault(nombre, definicion.group(2))
    return requisitos, verificaciones, verifica


def _elemento(requisito: str, pruebas: list[str], modelo: tuple[set[str], set[str], dict[str, str]]) -> str | None:
    """Elemento del modelo que representa al requisito, del más útil al menos útil."""
    requisitos, verificaciones, verifica = modelo
    nombre = requisito.replace("-", "_")
    if nombre in verifica:
        return verifica[nombre]
    # Sin ``verify`` legible: la verificación que se llama como una de sus pruebas (test_VER_001 -> VER_001).
    for prueba in pruebas:
        candidata = prueba.removeprefix("test_").split("[")[0]
        if candidata in verificaciones:
            return candidata
    return nombre if nombre in requisitos else None


def _porcentajes(numeros: dict[str, int], total: int) -> dict[str, float]:
    """Porcentajes con un decimal que suman exactamente 100 (reparto del resto mayor)."""
    if total == 0:
        return {clave: 0.0 for clave in numeros}
    decimas = {clave: 1000 * n // total for clave, n in numeros.items()}
    restos = sorted(numeros, key=lambda clave: (1000 * numeros[clave]) % total, reverse=True)
    for clave in restos[: 1000 - sum(decimas.values())]:
        decimas[clave] += 1
    return {clave: d / 10 for clave, d in decimas.items()}


def calcular(requisitos: list[dict], resultados: list[dict], modelo: str | None) -> dict:
    """Calcula el informe a partir de los requisitos de la entrada y los resultados de ``correcto``."""
    nombres = elementos_del_modelo(modelo or "")
    ids = [r["id"] for r in requisitos]
    filas = []
    for identificador in ids:
        suyos = [r for r in resultados if r["verifica"] == identificador]
        pruebas = [r["prueba"] for r in suyos]
        filas.append(
            {
                "id": identificador,
                "veredicto": veredicto([r["resultado"] for r in suyos]),
                "elemento_modelo": _elemento(identificador, pruebas, nombres),
                "pruebas": pruebas,
            }
        )

    numeros = {v: sum(1 for f in filas if f["veredicto"] == v) for v in (CUMPLE, FALLA, SIN_PRUEBA)}
    porcentajes = _porcentajes(numeros, len(filas))
    con_prueba = numeros[CUMPLE] + numeros[FALLA]
    cobertura: dict = {
        "requisitos": len(filas),
        # Cobertura estructural: requisitos con al menos una prueba trazada.
        "con_prueba": {"numero": con_prueba, "porcentaje": round(porcentajes[CUMPLE] + porcentajes[FALLA], 1)},
    }
    cobertura.update({v: {"numero": numeros[v], "porcentaje": porcentajes[v]} for v in numeros})
    return {
        "requisitos": filas,
        "cobertura": cobertura,
        # Pruebas que no dicen qué requisito verifican o que citan uno que no está en la entrada.
        "pruebas_sin_requisito": [r["prueba"] for r in resultados if r["verifica"] not in ids],
    }


def _entrada(raiz: Path, ruta: str) -> Path:
    """Ruta de una entrada de ``meta.json``, que debe quedar dentro de la raíz de datos."""
    raiz = Path(raiz).resolve()
    archivo = (raiz / ruta).resolve()
    if not archivo.is_relative_to(raiz):
        raise ValueError(f"la entrada {ruta!r} está fuera de la raíz de datos")
    return archivo


def requisitos_de(carpeta: Path, raiz: Path) -> list[dict]:
    """Requisitos de la entrada de la corrida (``meta.json`` dice de qué archivo salieron)."""
    meta = leer_json(Path(carpeta) / "meta.json")
    return leer_json(_entrada(raiz, meta["entradas"]["requisitos"]))


def generar(carpeta: Path, raiz: Path) -> dict:
    """Escribe ``<carpeta>/informe.json`` y lo devuelve."""
    carpeta = Path(carpeta)
    resultados = carpeta / "resultados" / f"{CORRECTO}.json"
    if not resultados.is_file():
        raise SinEjecutar(f"la corrida {carpeta.name} no se ha ejecutado contra la variante {CORRECTO}")
    modelo = carpeta / "modelo.sysml"
    informe = {
        "corrida": carpeta.name,
        "variante": CORRECTO,
        **calcular(
            requisitos_de(carpeta, raiz),
            leer_json(resultados),
            modelo.read_text(encoding="utf-8") if modelo.is_file() else None,
        ),
    }
    escribir_json(carpeta / "informe.json", informe)
    return informe
