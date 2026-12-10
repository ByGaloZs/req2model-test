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

REPOSITORIO = Path(__file__).resolve().parents[2]
DATOS_EVAL = Path(__file__).resolve().parent / "datos" / "evaluacion"
PLANTILLA_CSV = REPOSITORIO / "evaluacion" / "revisiones" / "plantilla.csv"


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


def _preparar_cerradura_sintetica(raiz: Path, detecciones_h: list[set[str]], detecciones_r: list[set[str]]) -> None:
    reqs = [{"id": f"REQ-00{i}", "texto": f"Requisito {i}", "tipo": "funcional"} for i in range(1, 5)]
    dir_ent = raiz / "entradas" / "cerradura"
    dir_ent.mkdir(parents=True, exist_ok=True)
    (dir_ent / "requisitos.json").write_text(json.dumps(reqs), encoding="utf-8")

    errores = [f"E0{i}" for i in range(1, 7)]
    filas = "\n".join(f"| `{eid}` | REQ-001 (plazo) | Error `{eid}` |" for eid in errores)
    dir_sim = raiz / "simuladores" / "cerradura"
    dir_sim.mkdir(parents=True, exist_ok=True)
    (dir_sim / "errores.md").write_text(
        f"# Errores\n\nSe activan con `CERRADURA_ERRORES`.\n\n| Id | Requisito | Comportamiento |\n|---|---|---|\n{filas}\n",
        encoding="utf-8",
    )

    sysml_valido = (raiz / "salidas" / "20261207-1000-enchufe-herramienta-1" / "modelo.sysml").read_text(encoding="utf-8")
    for rama, grupos in (("herramienta", detecciones_h), ("referencia", detecciones_r)):
        for idx, detectados in enumerate(grupos, 1):
            carpeta = raiz / "salidas" / f"20261208-1200-cerradura-{rama}-{idx}"
            (carpeta / "resultados").mkdir(parents=True, exist_ok=True)
            meta = {
                "corrida": carpeta.name,
                "rama": rama,
                "dispositivo": "cerradura",
                "sdk": {"nombre": "copilot"},
                "llm": {"modelo": "m"},
                "intentos": 1,
                "valida": True,
            }
            (carpeta / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
            (carpeta / "modelo.sysml").write_text(sysml_valido if rama == "herramienta" else "", encoding="utf-8")
            if rama == "herramienta":
                (carpeta / "descripcion.json").write_text(
                    json.dumps({"requisitos": [{"id": r["id"]} for r in reqs]}), encoding="utf-8"
                )
            ok = [{"prueba": "test_1", "verifica": "REQ-001", "resultado": "pasa"}]
            (carpeta / "resultados" / "correcto.json").write_text(json.dumps(ok), encoding="utf-8")
            for eid in errores:
                res_err = [{"prueba": "test_1", "verifica": "REQ-001", "resultado": "falla" if eid in detectados else "pasa"}]
                (carpeta / "resultados" / f"{eid}.json").write_text(json.dumps(res_err), encoding="utf-8")


def test_calculo_cerradura_y_enchufe_sin_cambios(raiz_eval):
    esperados = json.loads((raiz_eval / "esperados.json").read_text(encoding="utf-8"))
    _preparar_cerradura_sintetica(
        raiz_eval,
        detecciones_h=[{"E01", "E02", "E03", "E04", "E05"}, {"E01", "E02", "E03", "E04"}],
        detecciones_r=[{"E01", "E02"}, {"E01"}],
    )

    enchufe = calcular_metricas(raiz_eval, "enchufe")
    assert enchufe["ramas"]["herramienta"]["deteccion_errores"]["media"] == esperados["herramienta"]["deteccion_errores"]["media"]
    assert enchufe["ramas"]["referencia"]["deteccion_errores"]["media"] == esperados["referencia"]["deteccion_errores"]["media"]

    cerradura = calcular_metricas(raiz_eval, "cerradura")
    assert cerradura["dispositivo"] == "cerradura"
    assert len(cerradura["errores"]) == 6
    assert cerradura["ramas"]["herramienta"]["deteccion_errores"]["media"] == 75.0
    assert cerradura["ramas"]["referencia"]["deteccion_errores"]["media"] == 25.0


def test_prueba_con_varios_requisitos_no_duplica_deteccion(raiz_eval):
    ref2 = raiz_eval / "salidas" / "20261207-1005-enchufe-referencia-2" / "resultados"
    # En correcto pasa test_multi cubriendo REQ-002 y REQ-005 (REQ-005 estaba sin cobertura).
    ok = json.loads((ref2 / "correcto.json").read_text(encoding="utf-8"))
    ok = [
        {"prueba": "test_multi", "verifica": "REQ-002", "resultado": "pasa"},
        {"prueba": "test_multi", "verifica": "REQ-005", "resultado": "pasa"},
        *[r for r in ok if r["verifica"] != "REQ-002"],
    ]
    (ref2 / "correcto.json").write_text(json.dumps(ok), encoding="utf-8")
    e01 = json.loads((ref2 / "E01.json").read_text(encoding="utf-8"))
    e01.extend(
        [
            {"prueba": "test_multi", "verifica": "REQ-002", "resultado": "falla"},
            {"prueba": "test_multi", "verifica": "REQ-005", "resultado": "falla"},
        ]
    )
    (ref2 / "E01.json").write_text(json.dumps(e01), encoding="utf-8")

    res = calcular_metricas(raiz_eval, "enchufe")
    ref2_info = next(c for c in res["ramas"]["referencia"]["corridas"] if c["corrida"].endswith("referencia-2"))
    # Pasan a cubrirse REQ-005 además de REQ-001..004 -> 4/5 = 80.0 %.
    assert ref2_info["cobertura_estructural"] == 80.0
    assert ref2_info["deteccion_errores"] == 25.0


def test_generalizacion_cerradura_caida_no_cambia_decision_hipotesis(raiz_eval, capsys):
    # Enchufe: 87.5 % en herramienta. Cerradura: 50.0 % en herramienta (-37.5 pp, >= 20 pp de caída).
    _preparar_cerradura_sintetica(
        raiz_eval,
        detecciones_h=[{"E01", "E02", "E03"}, {"E01", "E02", "E03"}],
        detecciones_r=[{"E01", "E02"}, {"E01", "E02"}],
    )

    res = calcular_y_guardar(raiz_eval, "enchufe")
    assert res["decision"]["veredicto"] == HIPOTESIS_ACEPTADA
    assert "generalizacion" in res
    assert res["generalizacion"]["diferencias_vs_base"]["herramienta"]["deteccion_errores"] == -37.5

    md = (raiz_eval / "docs" / "resultados.md").read_text(encoding="utf-8")
    assert "Enchufe (Herramienta)" in md
    assert "Cerradura (Herramienta)" in md
    assert "Caída de generalización" in md

    assert main(["calcular", "--dispositivo", "cerradura", "--raiz", str(raiz_eval)]) == 0
    salida = capsys.readouterr().out
    assert "se decide solo con el enchufe" in salida
    assert (raiz_eval / "evaluacion" / "resultados-cerradura.json").is_file()
    res_json = json.loads((raiz_eval / "evaluacion" / "resultados.json").read_text(encoding="utf-8"))
    assert res_json["decision"]["veredicto"] == HIPOTESIS_ACEPTADA


def test_revision_de_un_solo_revisor_no_falla_y_muestra_desglose(raiz_eval):
    for csv_path in (raiz_eval / "evaluacion" / "revisiones").glob("*.javier.csv"):
        csv_path.unlink()

    res = calcular_y_guardar(raiz_eval, "enchufe")
    rev_h = res["ramas"]["herramienta"]["requisitos_verificados"]
    rev_r = res["ramas"]["referencia"]["requisitos_verificados"]
    assert rev_h["acuerdo_medio"] is None
    assert rev_r["acuerdo_medio"] is None
    assert rev_h["por_revisor"] == {"gustavo": 80.0}
    assert rev_r["por_revisor"] == {"gustavo": 60.0}

    md = (raiz_eval / "docs" / "resultados.md").read_text(encoding="utf-8")
    assert "gustavo: H 80.0 % / R 60.0 %" in md
    assert "pendiente del segundo revisor" in md


def test_revisiones_reales_cumplen_plantilla_y_requisitos():
    dir_rev = REPOSITORIO / "evaluacion" / "revisiones"
    archivos = sorted(p for p in dir_rev.glob("*.csv") if p.name != "plantilla.csv")
    assert archivos

    cabecera = PLANTILLA_CSV.read_text(encoding="utf-8").strip().split(",")
    for csv_path in archivos:
        corrida = csv_path.name.rsplit(".", 2)[0]
        dispositivo = "cerradura" if "-cerradura-" in corrida else "enchufe"
        ids_req = [
            r["id"] for r in json.loads((REPOSITORIO / "entradas" / dispositivo / "requisitos.json").read_text(encoding="utf-8"))
        ]
        with csv_path.open(encoding="utf-8", newline="") as fh:
            lector = csv.DictReader(fh)
            assert lector.fieldnames == cabecera
            filas = list(lector)
        assert [f["requisito"] for f in filas] == ids_req
        for fila in filas:
            pruebas = fila["pruebas"].split()
            if not pruebas:
                assert fila["prueba_revisada"] == ""
                assert fila["condicion"] == ""
                assert fila["resultado"] == ""
                assert fila["plazo"] == ""
            else:
                assert fila["prueba_revisada"] in pruebas
                assert fila["condicion"] in ("si", "no")
                assert fila["resultado"] in ("si", "no")
                assert fila["plazo"] in ("si", "no", "na")
