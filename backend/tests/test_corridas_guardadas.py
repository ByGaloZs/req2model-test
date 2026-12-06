"""Estructura de las corridas guardadas (spec ``salidas-guardadas``).

Comprueba cada corrida real de ``salidas/`` y, con corridas hechas a mano en un
directorio temporal, que la comprobación detecta lo que no cumple el contrato.

    python -m pytest tests/test_corridas_guardadas.py
"""

import json
import os
from pathlib import Path

import pytest
from estructura_corrida import comprobar_estructura

RAIZ = Path(os.environ.get("REQ2MODEL_RAIZ", Path(__file__).resolve().parents[2]))
CORRIDAS = sorted(p for p in (RAIZ / "salidas").iterdir() if p.is_dir()) if (RAIZ / "salidas").is_dir() else []


@pytest.mark.skipif(not CORRIDAS, reason="no hay corridas guardadas en salidas/")
@pytest.mark.parametrize("carpeta", CORRIDAS, ids=[c.name for c in CORRIDAS])
def test_corrida_guardada(carpeta):
    comprobar_estructura(carpeta)


# --- Corridas hechas a mano ---------------------------------------------------


def _escribir(ruta: Path, contenido) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    texto = contenido if isinstance(contenido, str) else json.dumps(contenido, ensure_ascii=False)
    ruta.write_text(texto, encoding="utf-8")


def _meta(nombre: str, rama: str, intentos: int, valida) -> dict:
    return {
        "corrida": nombre,
        "rama": rama,
        "dispositivo": "enchufe",
        "fecha": "2026-12-06T10:30:00+01:00",
        "llm": {"modelo": "m1", "version": "m1"},
        "sdk": {"nombre": "microsoft-copilot-sdk", "version": "2.0.7"},
        "entradas": {"requisitos": "entradas/enchufe/requisitos.json", "contexto": "entradas/enchufe/contexto.md"},
        "intentos": intentos,
        "valida": valida,
    }


@pytest.fixture
def herramienta(tmp_path) -> Path:
    """Corrida con un turno sin submit_model y una corrección válida."""
    c = tmp_path / "20261206-1030-enchufe-herramienta-1"
    _escribir(c / "meta.json", {**_meta(c.name, "herramienta", 2, True), "max_intentos": 3, "validador": "completo"})
    for nombre in ("01-sistema.md", "02-usuario.md", "03-correccion.md"):
        _escribir(c / "prompts" / nombre, "…")
    _escribir(c / "respuestas" / "02-respuesta.md", "texto sin herramienta")
    _escribir(c / "respuestas" / "03-respuesta.md", "")
    _escribir(c / "respuestas" / "03-submit_model.json", {"descripcion": {}})
    _escribir(c / "descripcion.json", {})
    _escribir(c / "validacion.json", [
        {"intento": 1, "errores": [{"ruta": "", "codigo": "sin_submit_model", "mensaje": "…"}]},
        {"intento": 2, "errores": []},
    ])
    return c


@pytest.fixture
def referencia(tmp_path) -> Path:
    c = tmp_path / "20261206-1030-enchufe-referencia-1"
    meta = _meta(c.name, "referencia", 1, None)
    meta["extraccion"] = {"modelo": True, "pruebas": False}
    _escribir(c / "meta.json", meta)
    for nombre in ("01-sistema.md", "02-usuario.md"):
        _escribir(c / "prompts" / nombre, "…")
    _escribir(c / "respuestas" / "02-respuesta.md", "```sysml\n```")
    _escribir(c / "modelo.sysml", "")
    _escribir(c / "pruebas" / "test_enchufe.py", "")
    return c


def _editar_json(ruta: Path, cambio) -> None:
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    cambio(datos)
    _escribir(ruta, datos)


def test_acepta_las_corridas_del_contrato(herramienta, referencia):
    assert comprobar_estructura(herramienta)["max_intentos"] == 3
    assert comprobar_estructura(referencia)["extraccion"] == {"modelo": True, "pruebas": False}


def test_rechaza_un_campo_fuera_del_contrato(herramienta):
    _editar_json(herramienta / "meta.json", lambda m: m.update(notas="corrida de prueba"))
    with pytest.raises(AssertionError, match="fuera del contrato"):
        comprobar_estructura(herramienta)


def test_rechaza_un_opcional_de_la_otra_rama(referencia):
    _editar_json(referencia / "meta.json", lambda m: m.update(max_intentos=3))
    with pytest.raises(AssertionError, match="fuera del contrato"):
        comprobar_estructura(referencia)


def test_rechaza_intentos_fuera_de_orden(herramienta):
    _editar_json(herramienta / "validacion.json", lambda v: v[1].update(intento=3))
    with pytest.raises(AssertionError, match="fuera de orden"):
        comprobar_estructura(herramienta)


def test_rechaza_un_error_de_generacion_con_ruta(herramienta):
    _editar_json(herramienta / "validacion.json", lambda v: v[0]["errores"][0].update(ruta="/temas"))
    with pytest.raises(AssertionError, match="ruta vacía"):
        comprobar_estructura(herramienta)


def test_rechaza_valida_que_no_coincide(herramienta):
    _editar_json(herramienta / "meta.json", lambda m: m.update(valida=False))
    with pytest.raises(AssertionError, match="valida no coincide"):
        comprobar_estructura(herramienta)


@pytest.mark.parametrize("nombre", ["respuesta-02.md", "02-submit model.json", "05-respuesta.md"])
def test_rechaza_respuestas_mal_nombradas(herramienta, nombre):
    _escribir(herramienta / "respuestas" / nombre, "")
    with pytest.raises(AssertionError, match="respuesta"):
        comprobar_estructura(herramienta)


def test_acepta_varias_llamadas_en_un_turno(herramienta):
    _escribir(herramienta / "respuestas" / "03-submit_model-2.json", {})
    comprobar_estructura(herramienta)


def test_la_referencia_solo_tiene_una_respuesta(referencia):
    _escribir(referencia / "respuestas" / "02-submit_model.json", {})
    with pytest.raises(AssertionError, match="solo tiene 02-respuesta.md"):
        comprobar_estructura(referencia)


def test_la_herramienta_exige_validador(herramienta):
    _editar_json(herramienta / "meta.json", lambda m: m.pop("validador"))
    with pytest.raises(AssertionError, match="faltan en meta.json: \\['validador'\\]"):
        comprobar_estructura(herramienta)


def test_rechaza_un_validador_desconocido(herramienta):
    _editar_json(herramienta / "meta.json", lambda m: m.update(validador="reglas"))
    with pytest.raises(AssertionError, match="validador no válido"):
        comprobar_estructura(herramienta)


def test_la_referencia_no_lleva_validador(referencia):
    _editar_json(referencia / "meta.json", lambda m: m.update(validador="completo"))
    with pytest.raises(AssertionError, match="fuera del contrato"):
        comprobar_estructura(referencia)
