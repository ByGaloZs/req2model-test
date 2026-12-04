"""Corridas guardadas, referencia de IA directa y configuración del SDK (tareas 3.1, 3.2 y 2.3)."""

import json
import re
from pathlib import Path

import pytest
from conftest import FECHA, SCHEMA

from req2model.generacion.cliente import ClienteLLMFalso, llamar_submit, solo_texto
from req2model.generacion.corrida import CorridaExistente, guardar, nombre_corrida
from req2model.generacion.generar import extraer_bloque, generar_herramienta, generar_referencia

CLAVES_META = {"corrida", "rama", "dispositivo", "fecha", "llm", "sdk", "entradas", "intentos", "valida"}


def comprobar_estructura(carpeta: Path) -> dict:
    """Prueba de estructura de una corrida según ``salidas-guardadas``.

    Se puede usar también sobre las corridas reales de ``salidas/`` (tarea 4.1).
    """
    assert re.fullmatch(r"\d{8}-\d{4}-[a-z0-9_-]+-(herramienta|referencia)-\d+", carpeta.name)
    meta = json.loads((carpeta / "meta.json").read_text(encoding="utf-8"))
    assert CLAVES_META <= set(meta)
    assert meta["corrida"] == carpeta.name
    assert set(meta["llm"]) >= {"modelo", "version"} and set(meta["sdk"]) >= {"nombre", "version"}
    assert re.search(r"[+-]\d{2}:\d{2}$|Z$", meta["fecha"]), "la fecha debe llevar zona"

    prompts = sorted(p.name for p in (carpeta / "prompts").iterdir())
    assert prompts[0] == "01-sistema.md" and prompts[1] == "02-usuario.md"
    assert all(re.fullmatch(r"\d{2}-(sistema|usuario|correccion)\.md", p) for p in prompts)
    assert len(prompts) == meta["intentos"] + 1
    assert any((carpeta / "respuestas").iterdir())

    if meta["rama"] == "herramienta":
        assert isinstance(meta["valida"], bool)
        json.loads((carpeta / "descripcion.json").read_text(encoding="utf-8"))
        validacion = json.loads((carpeta / "validacion.json").read_text(encoding="utf-8"))
        assert len(validacion) == meta["intentos"]
        for intento in validacion:
            assert all(set(e) == {"ruta", "codigo", "mensaje"} for e in intento["errores"])
    else:
        assert meta["valida"] is None
        assert (carpeta / "modelo.sysml").is_file()
        assert (carpeta / "pruebas" / f"test_{meta['dispositivo']}.py").is_file()
    return meta


# --- 3.1 Corrida guardada ---------------------------------------------------


def test_nombre_de_la_corrida():
    assert nombre_corrida(FECHA, "enchufe", "herramienta", 2) == "20261206-1030-enchufe-herramienta-2"


def test_guarda_la_corrida_de_la_herramienta(tmp_path, validador_schema, entradas, sin_plazo, ejemplo):
    cliente = ClienteLLMFalso([llamar_submit(sin_plazo), solo_texto("perdón"), llamar_submit(ejemplo)])
    corrida = generar_herramienta(cliente, validador_schema, entradas, SCHEMA, FECHA)
    carpeta = guardar(corrida, tmp_path, cliente.datos())

    meta = comprobar_estructura(carpeta)
    assert carpeta.name == "20261206-1030-enchufe-herramienta-1"
    assert meta["valida"] is True and meta["intentos"] == 3
    assert meta["llm"] == {"modelo": "modelo-falso", "version": "modelo-falso-1"}
    assert meta["entradas"] == {"requisitos": "entradas/enchufe/requisitos.json", "contexto": "entradas/enchufe/contexto.md"}
    assert meta["fecha"] == "2026-12-06T10:30:00+01:00"
    assert sorted(p.name for p in (carpeta / "prompts").iterdir()) == [
        "01-sistema.md", "02-usuario.md", "03-correccion.md", "04-correccion.md",
    ]
    assert "submit_model" in (carpeta / "prompts" / "01-sistema.md").read_text(encoding="utf-8")
    usuario = (carpeta / "prompts" / "02-usuario.md").read_text(encoding="utf-8")
    assert "REQ-001" in usuario and "cmnd/enchufe/POWER" in usuario
    assert json.loads((carpeta / "descripcion.json").read_text(encoding="utf-8")) == ejemplo
    assert json.loads((carpeta / "respuestas" / "02-submit_model.json").read_text(encoding="utf-8")) == {
        "descripcion": sin_plazo
    }
    assert (carpeta / "respuestas" / "03-respuesta.md").read_text(encoding="utf-8").strip() == "perdón"


def test_intentos_agotados_guarda_la_ultima_y_los_errores(tmp_path, validador_schema, entradas, sin_plazo):
    cliente = ClienteLLMFalso([llamar_submit(sin_plazo)] * 3)
    carpeta = guardar(generar_herramienta(cliente, validador_schema, entradas, SCHEMA, FECHA), tmp_path, cliente.datos())
    meta = comprobar_estructura(carpeta)
    assert meta["valida"] is False
    assert json.loads((carpeta / "descripcion.json").read_text(encoding="utf-8")) == sin_plazo
    assert len(json.loads((carpeta / "validacion.json").read_text(encoding="utf-8"))) == 3


def test_no_sobrescribe_una_corrida(tmp_path, validador_schema, entradas, ejemplo):
    cliente = ClienteLLMFalso([llamar_submit(ejemplo)] * 2)
    guardar(generar_herramienta(cliente, validador_schema, entradas, SCHEMA, FECHA), tmp_path, cliente.datos())
    with pytest.raises(CorridaExistente):
        guardar(generar_herramienta(cliente, validador_schema, entradas, SCHEMA, FECHA), tmp_path, cliente.datos())


# --- 3.2 Referencia ---------------------------------------------------------

RESPUESTA_COMPLETA = """Aquí está el modelo:

```sysml
package Enchufe {
    part def Rele;
}
```

Y las pruebas:

```python
import pytest

@pytest.mark.verifica("REQ-001")
def test_enciende():
    assert True
```

```python
# segundo bloque, no se usa
```
"""


def test_extraer_bloques():
    assert extraer_bloque(RESPUESTA_COMPLETA, ("sysml",)).startswith("package Enchufe {")
    pruebas = extraer_bloque(RESPUESTA_COMPLETA, ("python",))
    assert "def test_enciende" in pruebas and "segundo bloque" not in pruebas
    assert extraer_bloque("sin bloques", ("python",)) is None


def test_referencia_con_modelo_y_pruebas(tmp_path, entradas):
    cliente = ClienteLLMFalso([solo_texto(RESPUESTA_COMPLETA)])
    corrida = generar_referencia(cliente, entradas, FECHA)
    carpeta = guardar(corrida, tmp_path, cliente.datos())

    meta = comprobar_estructura(carpeta)
    assert meta["rama"] == "referencia" and meta["intentos"] == 1 and meta["valida"] is None
    assert meta["extraccion"] == {"modelo": True, "pruebas": True}
    assert sorted(p.name for p in (carpeta / "prompts").iterdir()) == ["01-sistema.md", "02-usuario.md"]
    assert [p.name for p in (carpeta / "respuestas").iterdir()] == ["02-respuesta.md"]
    assert (carpeta / "modelo.sysml").read_text(encoding="utf-8").startswith("package Enchufe")
    assert "def test_enciende" in (carpeta / "pruebas" / "test_enchufe.py").read_text(encoding="utf-8")
    assert not (carpeta / "descripcion.json").exists()


def test_referencia_sin_herramientas_ni_schema(entradas):
    cliente = ClienteLLMFalso([solo_texto(RESPUESTA_COMPLETA)])
    generar_referencia(cliente, entradas, FECHA)
    sesion = cliente.sesiones[0]
    assert sesion.herramientas == {}
    assert len(sesion.mensajes) == 1
    texto = sesion.sistema + sesion.mensajes[0]
    assert "descripcion.schema.json" not in texto and "$schema" not in texto
    assert "@pytest.mark.verifica" in sesion.mensajes[0]


def test_referencia_sin_bloque_python(tmp_path, entradas):
    cliente = ClienteLLMFalso([solo_texto("```sysml\npart def X;\n```\nNo sé escribir las pruebas.")])
    carpeta = guardar(generar_referencia(cliente, entradas, FECHA), tmp_path, cliente.datos())
    meta = json.loads((carpeta / "meta.json").read_text(encoding="utf-8"))
    assert meta["extraccion"] == {"modelo": True, "pruebas": False}
    assert (carpeta / "pruebas" / "test_enchufe.py").read_text(encoding="utf-8") == ""


# --- 2.3 Configuración del Copilot SDK (sin red) ----------------------------


def test_la_sesion_del_sdk_solo_tiene_submit_model(validador_schema):
    pytest.importorskip("copilot")
    from req2model.generacion.copilot_sdk import opciones_sesion
    from req2model.generacion.generar import submit_model

    opciones = opciones_sesion("m", "sistema", [submit_model(validador_schema, [])])
    assert opciones["tools"]["available_tools"] == ["custom:submit_model"]
    [herramienta] = opciones["tools"]["definitions"]
    assert herramienta.name == "submit_model" and herramienta.is_terminal
    assert opciones["system_message"] == {"mode": "replace", "content": "sistema"}


def test_la_sesion_del_sdk_de_la_referencia_no_tiene_herramientas():
    pytest.importorskip("copilot")
    from req2model.generacion.copilot_sdk import opciones_sesion

    opciones = opciones_sesion("m", "sistema", [])
    assert opciones["tools"] == {"definitions": [], "available_tools": []}


def test_el_manejador_del_sdk_pasa_los_argumentos(validador_schema, ejemplo):
    pytest.importorskip("copilot")
    from copilot.tools import ToolInvocation

    from req2model.generacion.copilot_sdk import opciones_sesion
    from req2model.generacion.generar import submit_model

    envios = []
    [herramienta] = opciones_sesion("m", "s", [submit_model(validador_schema, envios)])["tools"]["definitions"]
    resultado = herramienta.handler(ToolInvocation(tool_name="submit_model", arguments={"descripcion": ejemplo}))
    assert envios == [({"descripcion": ejemplo}, ejemplo, [])]
    assert "válida" in resultado.text_result_for_llm


def test_respuestas_tras_un_turno_sin_herramienta(tmp_path, validador_schema, entradas, ejemplo):
    cliente = ClienteLLMFalso([solo_texto("aquí va"), llamar_submit(ejemplo, texto="hecho")])
    carpeta = guardar(generar_herramienta(cliente, validador_schema, entradas, SCHEMA, FECHA), tmp_path, cliente.datos())
    assert sorted(p.name for p in (carpeta / "respuestas").iterdir()) == [
        "02-respuesta.md", "03-respuesta.md", "03-submit_model.json",
    ]
    validacion = json.loads((carpeta / "validacion.json").read_text(encoding="utf-8"))
    assert [v["intento"] for v in validacion] == [1, 2]
    assert validacion[0]["errores"][0]["codigo"] == "sin_submit_model"
    assert json.loads((carpeta / "meta.json").read_text(encoding="utf-8"))["max_intentos"] == 3
    assert not (carpeta / "modelo.sysml").exists() and not (carpeta / "pruebas").exists()


def test_los_prompts_no_incluyen_el_ejemplo_del_enchufe(entradas, validador_schema, ejemplo):
    from conftest import EJEMPLO

    nombre = ejemplo["dispositivo"]["nombre"]
    cliente = ClienteLLMFalso([llamar_submit(ejemplo), solo_texto("")])
    generar_herramienta(cliente, validador_schema, entradas, SCHEMA, FECHA)
    generar_referencia(cliente, entradas, FECHA)
    for sesion in cliente.sesiones:
        texto = sesion.sistema + "".join(sesion.mensajes)
        assert EJEMPLO.name not in texto and nombre not in texto
