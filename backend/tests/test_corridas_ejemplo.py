"""Las corridas de ejemplo de ``tests/datos/`` cumplen la spec ``salidas-guardadas``.

Son el doble del resto del flujo para el cambio ``informe-web``: si dejan de cumplir
el contrato, las pruebas de la ejecución, el informe y la API dejan de ser fiables.
"""

import json
import os
import re
from pathlib import Path

import pytest
from datos_ejemplo import CORRIDAS, DATOS, HERRAMIENTA, REFERENCIA
from estructura_corrida import comprobar_estructura
from jsonschema import Draft202012Validator

RAIZ = Path(os.environ.get("REQ2MODEL_RAIZ", Path(__file__).resolve().parents[2]))


def _leer(corrida: str, archivo: str) -> str:
    return (DATOS / "salidas" / corrida / archivo).read_text(encoding="utf-8")


@pytest.mark.parametrize("corrida", CORRIDAS)
def test_estructura_segun_salidas_guardadas(corrida):
    carpeta = DATOS / "salidas" / corrida
    meta = comprobar_estructura(carpeta)
    assert (carpeta / "modelo.sysml").is_file()
    assert (carpeta / "pruebas" / f"test_{meta['dispositivo']}.py").is_file()
    for ruta in meta["entradas"].values():
        assert (DATOS / ruta).is_file(), f"no existe la entrada {ruta}"


def test_las_entradas_de_ejemplo_son_los_cuatro_requisitos_del_contrato():
    requisitos = json.loads((DATOS / "entradas" / "enchufe" / "requisitos.json").read_text(encoding="utf-8"))
    assert [r["id"] for r in requisitos] == ["REQ-001", "REQ-002", "REQ-003", "REQ-004"]
    assert all({"id", "texto", "tipo", "fuente"} <= r.keys() for r in requisitos)


def test_la_herramienta_necesito_dos_intentos():
    meta = json.loads(_leer(HERRAMIENTA, "meta.json"))
    validacion = json.loads(_leer(HERRAMIENTA, "validacion.json"))
    assert meta["intentos"] == 2 and meta["valida"] is True
    assert [e["codigo"] for e in validacion[0]["errores"]] == ["tema_no_declarado"]
    assert validacion[1] == {"intento": 2, "errores": []}


def test_la_descripcion_de_la_herramienta_cumple_el_schema():
    schema = json.loads((RAIZ / "schemas" / "descripcion.schema.json").read_text(encoding="utf-8"))
    descripcion = json.loads(_leer(HERRAMIENTA, "descripcion.json"))
    assert list(Draft202012Validator(schema).iter_errors(descripcion)) == []


def test_nombres_trazables_en_la_herramienta():
    descripcion = json.loads(_leer(HERRAMIENTA, "descripcion.json"))
    modelo = _leer(HERRAMIENTA, "modelo.sysml")
    pruebas = _leer(HERRAMIENTA, "pruebas/test_enchufe.py")
    for requisito in descripcion["requisitos"]:
        assert f"requirement def {requisito['id'].replace('-', '_')}" in modelo
    for verificacion in descripcion["verificaciones"]:
        ver = verificacion["id"].replace("-", "_")
        req = verificacion["verifica"]
        assert re.search(rf"verification def {ver} \{{[^}}]*verify requirement {req.replace('-', '_')};", modelo)
        assert re.search(rf'@pytest\.mark\.verifica\("{req}"\)\ndef test_{ver}\(', pruebas)


def test_la_referencia_no_tiene_descripcion_ni_validacion():
    carpeta = DATOS / "salidas" / REFERENCIA
    assert not (carpeta / "descripcion.json").exists()
    assert not (carpeta / "validacion.json").exists()
    assert "@pytest.mark.verifica" in _leer(REFERENCIA, "pruebas/test_enchufe.py")
