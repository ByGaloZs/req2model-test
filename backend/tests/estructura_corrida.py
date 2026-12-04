"""Comprobación de estructura de una corrida guardada según la spec ``salidas-guardadas``.

La usan las pruebas del generador (con corridas hechas con el doble del LLM) y
``test_corridas_guardadas.py`` (con las corridas reales de ``salidas/``).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

CLAVES_META = {"corrida", "rama", "dispositivo", "fecha", "llm", "sdk", "entradas", "intentos", "valida"}
OPCIONALES_META = {
    "herramienta": {"max_intentos", "validador"},
    "referencia": {"extraccion", "aviso_modelo"},
}
# Obligatorios en una rama, además de CLAVES_META.
OBLIGATORIOS_RAMA = {"herramienta": {"validador"}, "referencia": set()}
TIPOS_VALIDADOR = {"completo", "solo_schema"}
ERRORES_DE_GENERACION = {"sin_submit_model", "sin_descripcion", "json_invalido"}

_NOMBRE = re.compile(r"\d{8}-\d{4}-[a-z0-9_-]+-(herramienta|referencia)-\d+")
_PROMPT = re.compile(r"(\d{2})-(sistema|usuario|correccion)\.md")
_RESPUESTA = re.compile(r"(\d{2})-(?:respuesta\.md|[a-z0-9_]+(?:-\d+)?\.json)")


def comprobar_estructura(carpeta: Path) -> dict:
    """Comprueba la corrida de ``carpeta`` y devuelve su ``meta.json``.

    Falla con ``AssertionError`` y un mensaje que dice qué no cumple la spec.
    """
    carpeta = Path(carpeta)
    assert _NOMBRE.fullmatch(carpeta.name), f"nombre de corrida no válido: {carpeta.name}"
    meta = json.loads((carpeta / "meta.json").read_text(encoding="utf-8"))
    rama = meta.get("rama")
    assert rama in OPCIONALES_META, f"rama no válida: {rama!r}"

    faltan = (CLAVES_META | OBLIGATORIOS_RAMA[rama]) - set(meta)
    assert not faltan, f"faltan en meta.json: {sorted(faltan)}"
    sobran = set(meta) - CLAVES_META - OPCIONALES_META[rama]
    assert not sobran, f"campos fuera del contrato en meta.json ({rama}): {sorted(sobran)}"
    assert meta["corrida"] == carpeta.name
    assert re.fullmatch(rf"\d{{8}}-\d{{4}}-{re.escape(meta['dispositivo'])}-{rama}-\d+", carpeta.name), (
        "el nombre no coincide con dispositivo y rama de meta.json"
    )
    assert set(meta["llm"]) >= {"modelo", "version"} and set(meta["sdk"]) >= {"nombre", "version"}
    assert re.search(r"[+-]\d{2}:\d{2}$|Z$", meta["fecha"]), "la fecha debe llevar zona"
    assert isinstance(meta["intentos"], int) and meta["intentos"] >= 1

    prompts = sorted(p.name for p in (carpeta / "prompts").iterdir())
    assert prompts[:2] == ["01-sistema.md", "02-usuario.md"], f"prompts iniciales: {prompts[:2]}"
    assert all(_PROMPT.fullmatch(p) for p in prompts), f"nombres de prompts: {prompts}"
    assert len(prompts) == meta["intentos"] + 1, "un prompt de sistema y uno por intento"
    turnos = {p[:2] for p in prompts if not p.startswith("01-")}

    respuestas = sorted(p.name for p in (carpeta / "respuestas").iterdir())
    assert respuestas, "respuestas/ vacía"
    for nombre in respuestas:
        coincide = _RESPUESTA.fullmatch(nombre)
        assert coincide, f"nombre de respuesta no válido: {nombre}"
        assert coincide.group(1) in turnos, f"{nombre} no corresponde a ningún prompt"

    if rama == "herramienta":
        _comprobar_herramienta(carpeta, meta)
    else:
        _comprobar_referencia(carpeta, meta, respuestas)
    return meta


def _comprobar_herramienta(carpeta: Path, meta: dict) -> None:
    assert isinstance(meta["valida"], bool)
    assert meta["validador"] in TIPOS_VALIDADOR, f"validador no válido: {meta['validador']!r}"
    if "max_intentos" in meta:
        assert isinstance(meta["max_intentos"], int) and meta["intentos"] <= meta["max_intentos"]
    json.loads((carpeta / "descripcion.json").read_text(encoding="utf-8"))
    validacion = json.loads((carpeta / "validacion.json").read_text(encoding="utf-8"))
    assert isinstance(validacion, list) and len(validacion) == meta["intentos"]
    for n, intento in enumerate(validacion, start=1):
        assert set(intento) == {"intento", "errores"}, f"intento {n}: claves {sorted(intento)}"
        assert intento["intento"] == n, f"intentos fuera de orden: {intento['intento']} en la posición {n}"
        for e in intento["errores"]:
            assert set(e) == {"ruta", "codigo", "mensaje"}, f"intento {n}: error con claves {sorted(e)}"
            if e["codigo"] in ERRORES_DE_GENERACION:
                assert e["ruta"] == "", f"intento {n}: {e['codigo']} debe llevar ruta vacía"
    for intento in validacion[:-1]:
        assert intento["errores"], f"intento {intento['intento']} sin errores y no es el último"
    assert (validacion[-1]["errores"] == []) == meta["valida"], "valida no coincide con el último intento"


def _comprobar_referencia(carpeta: Path, meta: dict, respuestas: list[str]) -> None:
    assert meta["valida"] is None
    assert meta["intentos"] == 1
    assert respuestas == ["02-respuesta.md"], f"la referencia solo tiene 02-respuesta.md: {respuestas}"
    assert (carpeta / "modelo.sysml").is_file()
    assert (carpeta / "pruebas" / f"test_{meta['dispositivo']}.py").is_file()
    if "extraccion" in meta:
        assert set(meta["extraccion"]) == {"modelo", "pruebas"}
        assert all(isinstance(v, bool) for v in meta["extraccion"].values())
    if "aviso_modelo" in meta:
        aviso = meta["aviso_modelo"]
        assert set(aviso) == {"modelo_referencia", "modelos_herramienta"}
        assert aviso["modelo_referencia"] == meta["llm"]["modelo"]
        assert meta["llm"]["modelo"] not in aviso["modelos_herramienta"]
