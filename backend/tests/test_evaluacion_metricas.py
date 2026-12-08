"""Pruebas de ``req2model.evaluacion.metricas`` y ``python -m req2model.evaluacion calcular``."""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import pytest

from req2model.evaluacion import (
    HIPOTESIS_ACEPTADA,
    HIPOTESIS_RECHAZADA,
    NO_APLICA,
    calcular_metricas,
    calcular_y_guardar,
    decidir_hipotesis,
)
from req2model.evaluacion.__main__ import main

DATOS_EVAL = Path(__file__).resolve().parent / "datos" / "evaluacion"
PLANTILLA_CSV = Path(__file__).resolve().parents[2] / "evaluacion" / "revisiones" / "plantilla.csv"


@pytest.fixture
def raiz_eval(tmp_path) -> Path:
    destino = tmp_path / "eval"
    shutil.copytree(DATOS_EVAL, destino)
    return destino


def test_estructura_del_doble_de_datos():
    esperados = json.loads((DATOS_EVAL / "esperados.json").read_text(encoding="utf-8"))
    assert set(esperados) == {"herramienta", "referencia", "diferencias", "veredicto"}

    salidas = sorted(p.name for p in (DATOS_EVAL / "salidas").iterdir() if p.is_dir())
    assert len([s for s in salidas if "herramienta" in s]) == 2
    assert len([s for s in salidas if "referencia" in s]) == 2

    cabecera_plantilla = PLANTILLA_CSV.read_text(encoding="utf-8").strip().split(",")
    for csv_path in sorted((DATOS_EVAL / "evaluacion" / "revisiones").glob("*.csv")):
        with csv_path.open(encoding="utf-8", newline="") as fh:
            lector = csv.DictReader(fh)
            assert lector.fieldnames == cabecera_plantilla
            assert len(list(lector)) == 5


def test_metricas_principales_y_de_control_contra_valores_a_mano(raiz_eval):
    esperados = json.loads((raiz_eval / "esperados.json").read_text(encoding="utf-8"))
    res = calcular_metricas(raiz_eval, "enchufe")

    h = res["ramas"]["herramienta"]
    r = res["ramas"]["referencia"]

    # Detección de errores (incluye escenario: prueba que ya fallaba en referencia-1/E03 no cuenta).
    assert h["deteccion_errores"]["media"] == esperados["herramienta"]["deteccion_errores"]["media"]
    assert h["deteccion_errores"]["desviacion_tipica"] == esperados["herramienta"]["deteccion_errores"]["desviacion_tipica"]
    assert r["deteccion_errores"]["media"] == esperados["referencia"]["deteccion_errores"]["media"]
    assert r["deteccion_errores"]["desviacion_tipica"] == esperados["referencia"]["deteccion_errores"]["desviacion_tipica"]
    ref1 = next(c for c in r["corridas"] if c["corrida"].endswith("referencia-1"))
    assert ref1["errores_detectados"] == ["E01", "E04"]

    # Cobertura, cumplimiento, validez y expresabilidad.
    assert h["cobertura_estructural"]["media"] == esperados["herramienta"]["cobertura_estructural"]["media"]
    assert h["cumplimiento_correcto"]["media"] == esperados["herramienta"]["cumplimiento_correcto"]["media"]
    assert h["validez_primera"]["media"] == esperados["herramienta"]["validez_primera"]
    assert h["validez_tras_correcciones"]["media"] == esperados["herramienta"]["validez_tras_correcciones"]
    assert h["validez_modelo_sysml"]["media"] == esperados["herramienta"]["validez_modelo_sysml"]["media"]
    assert h["expresabilidad"]["media"] == esperados["herramienta"]["expresabilidad"]["media"]

    assert r["cobertura_estructural"]["media"] == esperados["referencia"]["cobertura_estructural"]["media"]
    assert r["cumplimiento_correcto"]["media"] == esperados["referencia"]["cumplimiento_correcto"]["media"]
    assert r["validez_modelo_sysml"]["media"] == esperados["referencia"]["validez_modelo_sysml"]["media"]
    assert r["validez_primera"] == NO_APLICA
    assert r["validez_tras_correcciones"] == NO_APLICA
    assert r["expresabilidad"] == NO_APLICA


def test_metrica_revisores_y_desacuerdo(raiz_eval):
    esperados = json.loads((raiz_eval / "esperados.json").read_text(encoding="utf-8"))
    res = calcular_metricas(raiz_eval, "enchufe")

    rev_h = res["ramas"]["herramienta"]["requisitos_verificados"]
    rev_r = res["ramas"]["referencia"]["requisitos_verificados"]

    assert rev_h["disponible"] is True
    assert rev_h["media"] == esperados["herramienta"]["requisitos_verificados"]["media"]
    assert rev_h["acuerdo_medio"] == esperados["herramienta"]["requisitos_verificados"]["acuerdo"]

    assert rev_r["disponible"] is True
    assert rev_r["por_revisor"]["gustavo"] == esperados["referencia"]["requisitos_verificados"]["gustavo"]
    assert rev_r["por_revisor"]["javier"] == esperados["referencia"]["requisitos_verificados"]["javier"]
    assert rev_r["media"] == esperados["referencia"]["requisitos_verificados"]["media"]
    assert rev_r["acuerdo_medio"] == esperados["referencia"]["requisitos_verificados"]["acuerdo"]


def test_decision_de_hipotesis_aceptada_y_rechazada():
    h = {
        "deteccion_errores": {"media": 80.0},
        "requisitos_verificados": {"disponible": True, "media": 70.0},
    }
    r = {
        "deteccion_errores": {"media": 60.0},
        "requisitos_verificados": {"disponible": True, "media": 60.0},
    }
    # Mejora en una sola métrica (+20 pp en detección, +10 pp en verificados) -> rechazada.
    rechazada = decidir_hipotesis(h, r)
    assert rechazada["aceptada"] is False
    assert rechazada["veredicto"] == HIPOTESIS_RECHAZADA
    assert rechazada["diferencia_deteccion_pp"] == 20.0
    assert rechazada["diferencia_requisitos_verificados_pp"] == 10.0

    # Mejora >= 15 pp en ambas -> aceptada.
    h["requisitos_verificados"]["media"] = 75.0
    aceptada = decidir_hipotesis(h, r)
    assert aceptada["aceptada"] is True
    assert aceptada["veredicto"] == HIPOTESIS_ACEPTADA


def test_calculo_sin_revisiones_csv_usa_deteccion_y_no_falla(raiz_eval):
    shutil.rmtree(raiz_eval / "evaluacion" / "revisiones")
    res = calcular_metricas(raiz_eval, "enchufe")
    assert res["ramas"]["herramienta"]["requisitos_verificados"] == {"disponible": False, "valor": "no evaluada"}
    assert res["decision"]["diferencia_requisitos_verificados_pp"] is None
    assert res["decision"]["veredicto"] == HIPOTESIS_ACEPTADA


def test_reproducibilidad_y_orden_calcular(raiz_eval, capsys):
    assert main(["calcular", "--raiz", str(raiz_eval)]) == 0
    salida_1 = capsys.readouterr().out
    assert "hipótesis aceptada" in salida_1

    json_1 = (raiz_eval / "evaluacion" / "resultados.json").read_bytes()
    md_1 = (raiz_eval / "docs" / "resultados.md").read_bytes()

    assert main(["calcular", "--raiz", str(raiz_eval)]) == 0
    assert (raiz_eval / "evaluacion" / "resultados.json").read_bytes() == json_1
    assert (raiz_eval / "docs" / "resultados.md").read_bytes() == md_1


def test_excluye_corrida_sintetica_del_hito(raiz_eval):
    falsa = raiz_eval / "salidas" / "20261207-0904-enchufe-herramienta-1"
    shutil.copytree(raiz_eval / "salidas" / "20261207-1000-enchufe-herramienta-1", falsa)
    meta = json.loads((falsa / "meta.json").read_text(encoding="utf-8"))
    meta["corrida"] = falsa.name
    meta["sdk"] = {"nombre": "falso", "version": "0"}
    meta["llm"] = {"modelo": "ejemplo-a-mano", "version": "ejemplo-a-mano"}
    (falsa / "meta.json").write_text(json.dumps(meta), encoding="utf-8")

    res = calcular_y_guardar(raiz_eval, "enchufe")
    assert res["ramas"]["herramienta"]["num_corridas"] == 2
