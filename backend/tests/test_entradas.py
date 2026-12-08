"""Prueba de formato de las entradas: `entradas/<dispositivo>/requisitos.json`.

Cada archivo es una lista de requisitos con `id` (`REQ-NNN`, único), `texto`,
`tipo` (`funcional` o `seguridad`) y `fuente`, y cada dispositivo tiene su
`contexto.md` (spec `entrada-requisitos`).
"""

import json
import os
import re
from pathlib import Path

import pytest

RAIZ = Path(os.environ.get("REQ2MODEL_RAIZ", Path(__file__).resolve().parents[2]))
ARCHIVOS = sorted((RAIZ / "entradas").glob("*/requisitos.json"))
CAMPOS = {"id", "texto", "tipo", "fuente"}
TIPOS = {"funcional", "seguridad"}
PATRON_ID = re.compile(r"^REQ-\d{3}$")


def errores_de_formato(requisitos) -> list[str]:
    """Devuelve los problemas de formato de una lista de requisitos (vacía si es válida)."""
    if not isinstance(requisitos, list) or not requisitos:
        return ["el archivo debe ser una lista no vacía de requisitos"]
    errores = []
    vistos = set()
    for i, requisito in enumerate(requisitos):
        if not isinstance(requisito, dict):
            errores.append(f"[{i}] no es un objeto")
            continue
        faltan = CAMPOS - requisito.keys()
        if faltan:
            errores.append(f"[{i}] faltan campos: {', '.join(sorted(faltan))}")
        for campo in CAMPOS & requisito.keys():
            valor = requisito[campo]
            if not isinstance(valor, str) or not valor.strip():
                errores.append(f"[{i}] {campo} debe ser un texto no vacío")
        identificador = requisito.get("id")
        if isinstance(identificador, str):
            if not PATRON_ID.match(identificador):
                errores.append(f"[{i}] id {identificador!r} no tiene la forma REQ-NNN")
            if identificador in vistos:
                errores.append(f"[{i}] id repetido: {identificador}")
            vistos.add(identificador)
        if "tipo" in requisito and requisito["tipo"] not in TIPOS:
            errores.append(f"[{i}] tipo {requisito['tipo']!r} no es funcional ni seguridad")
    return errores


def test_hay_entradas():
    assert ARCHIVOS, "no hay ningún entradas/*/requisitos.json"


@pytest.mark.parametrize("archivo", ARCHIVOS, ids=lambda a: a.parent.name)
def test_formato_de_requisitos(archivo):
    requisitos = json.loads(archivo.read_text(encoding="utf-8"))
    assert errores_de_formato(requisitos) == []


@pytest.mark.parametrize("archivo", ARCHIVOS, ids=lambda a: a.parent.name)
def test_cada_dispositivo_tiene_contexto(archivo):
    contexto = archivo.parent / "contexto.md"
    assert contexto.is_file() and contexto.read_text(encoding="utf-8").strip()


def _requisito(**cambios):
    base = {"id": "REQ-001", "texto": "Texto.", "tipo": "funcional", "fuente": "Fuente."}
    base.update(cambios)
    return {k: v for k, v in base.items() if v is not None}


def test_detecta_un_requisito_sin_fuente():
    assert errores_de_formato([_requisito(fuente=None)])


def test_detecta_ids_repetidos():
    assert errores_de_formato([_requisito(), _requisito()])


def test_detecta_un_tipo_no_previsto():
    assert errores_de_formato([_requisito(tipo="rendimiento")])


def test_acepta_un_requisito_correcto():
    assert errores_de_formato([_requisito()]) == []


# --- Requisitos del enchufe (spec requisitos-enchufe del cambio simulador-enchufe) ---

ENCHUFE = RAIZ / "entradas" / "enchufe" / "requisitos.json"
EJEMPLO = RAIZ / "ejemplos" / "enchufe.descripcion.json"


def requisitos_enchufe() -> list[dict]:
    return json.loads(ENCHUFE.read_text(encoding="utf-8"))


def test_enchufe_recuento_y_seguridad():
    requisitos = requisitos_enchufe()
    assert 18 <= len(requisitos) <= 22, f"hay {len(requisitos)} requisitos del enchufe; deben ser entre 18 y 22"
    seguridad = [r for r in requisitos if r["tipo"] == "seguridad"]
    assert len(seguridad) >= 3, f"solo {len(seguridad)} requisitos de seguridad; deben ser al menos 3"


def test_enchufe_incluye_los_requisitos_del_ejemplo():
    ejemplo = json.loads(EJEMPLO.read_text(encoding="utf-8"))["requisitos"]
    por_id = {r["id"]: r for r in requisitos_enchufe()}
    for requisito in ejemplo:
        assert requisito["id"] in por_id, f"falta {requisito['id']} del ejemplo del contrato"
        assert por_id[requisito["id"]]["texto"] == requisito["texto"], f"{requisito['id']} no coincide con el ejemplo"


def test_enchufe_seguridad_cita_la_clausula_de_etsi():
    for requisito in requisitos_enchufe():
        if requisito["tipo"] == "seguridad":
            assert re.search(r"ETSI EN 303 645 V2\.1\.1, cláusula 5\.\d", requisito["fuente"]), (
                f"{requisito['id']}: la fuente debe indicar la cláusula de ETSI EN 303 645 V2.1.1"
            )


def test_enchufe_funcional_cita_la_documentacion_de_tasmota():
    for requisito in requisitos_enchufe():
        if requisito["tipo"] == "funcional":
            assert "https://tasmota.github.io/docs/" in requisito["fuente"], (
                f"{requisito['id']}: la fuente debe indicar la página de la documentación de Tasmota"
            )


# --- Requisitos de la cerradura (spec requisitos-cerradura del cambio cerradura-evaluacion) ---

CERRADURA = RAIZ / "entradas" / "cerradura" / "requisitos.json"


def test_cerradura_recuento_y_seguridad():
    requisitos = json.loads(CERRADURA.read_text(encoding="utf-8"))
    assert 8 <= len(requisitos) <= 12, f"hay {len(requisitos)} requisitos de la cerradura; deben ser entre 8 y 12"
    seguridad = [r for r in requisitos if r["tipo"] == "seguridad"]
    assert len(seguridad) >= 2, f"solo {len(seguridad)} requisitos de seguridad; deben ser al menos 2"


def test_cerradura_cita_home_assistant_o_etsi():
    for requisito in json.loads(CERRADURA.read_text(encoding="utf-8")):
        fuente = requisito["fuente"]
        if requisito["tipo"] == "funcional":
            assert "https://www.home-assistant.io/integrations/lock.mqtt/" in fuente, requisito["id"]
        else:
            assert re.search(r"ETSI EN 303 645 V2\.1\.1, cláusula 5\.\d", fuente), requisito["id"]


def test_cerradura_sin_errores_inyectados_en_las_entradas():
    for archivo in (RAIZ / "entradas" / "cerradura").iterdir():
        texto = archivo.read_text(encoding="utf-8")
        assert "CERRADURA_ERRORES" not in texto and not re.search(r"\bE0\d\b", texto), archivo.name
