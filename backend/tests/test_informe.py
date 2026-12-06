"""Escenarios de la spec ``informe-verificacion`` y del informe de ``salidas-guardadas``."""

import json
from pathlib import Path

import pytest
from datos_ejemplo import HERRAMIENTA, REFERENCIA, copiar_datos

from req2model.ejecucion.__main__ import main
from req2model.ejecucion.corridas import carpeta_de
from req2model.ejecucion.ejecutar import ejecutar
from req2model.ejecucion.informe import SinEjecutar, calcular, elementos_del_modelo, generar, veredicto


@pytest.fixture
def raiz(tmp_path) -> Path:
    return copiar_datos(tmp_path)


def _requisitos(*ids: str) -> list[dict]:
    return [{"id": i, "texto": "…", "tipo": "funcional", "fuente": "…"} for i in ids]


def _resultado(prueba: str, verifica: str | None, resultado: str) -> dict:
    return {"prueba": prueba, "verifica": verifica, "resultado": resultado}


def _fila(informe: dict, requisito: str) -> dict:
    return next(f for f in informe["requisitos"] if f["id"] == requisito)


# --- Requirement: Veredicto por requisito ------------------------------------


@pytest.mark.parametrize(
    ("resultados", "esperado"),
    [
        (["pasa"], "cumple"),
        (["pasa", "pasa"], "cumple"),
        (["pasa", "falla"], "falla"),
        (["pasa", "error"], "falla"),
        (["error"], "falla"),
        ([], "sin_prueba"),
    ],
)
def test_veredicto(resultados, esperado):
    assert veredicto(resultados) == esperado


def test_una_prueba_pasa_y_otra_falla():
    resultados = [_resultado("test_VER_002", "REQ-002", "pasa"), _resultado("test_VER_005", "REQ-002", "falla")]
    fila = _fila(calcular(_requisitos("REQ-002"), resultados, None), "REQ-002")
    assert fila["veredicto"] == "falla"
    assert fila["pruebas"] == ["test_VER_002", "test_VER_005"]


def test_requisito_sin_prueba_trazada():
    resultados = [_resultado("test_VER_001", "REQ-001", "pasa")]
    fila = _fila(calcular(_requisitos("REQ-001", "REQ-010"), resultados, None), "REQ-010")
    assert fila == {"id": "REQ-010", "veredicto": "sin_prueba", "elemento_modelo": None, "pruebas": []}


def test_pruebas_que_no_cargan_dejan_todo_sin_prueba():
    resultados = [_resultado("test_enchufe.py", None, "error")]
    informe = calcular(_requisitos("REQ-001", "REQ-002"), resultados, None)
    assert [f["veredicto"] for f in informe["requisitos"]] == ["sin_prueba", "sin_prueba"]
    assert informe["pruebas_sin_requisito"] == ["test_enchufe.py"]


def test_prueba_de_un_requisito_que_no_esta_en_la_entrada():
    resultados = [_resultado("test_x", "REQ-099", "pasa")]
    informe = calcular(_requisitos("REQ-001"), resultados, None)
    assert _fila(informe, "REQ-001")["veredicto"] == "sin_prueba"
    assert informe["pruebas_sin_requisito"] == ["test_x"]


# --- Requirement: Cobertura de la corrida ------------------------------------


def test_corrida_de_ejemplo(raiz):
    carpeta = carpeta_de(HERRAMIENTA, raiz)
    ejecutar(carpeta)
    informe = generar(carpeta, raiz)
    assert [f["veredicto"] for f in informe["requisitos"]] == ["cumple", "cumple", "falla", "sin_prueba"]
    cobertura = informe["cobertura"]
    assert cobertura["requisitos"] == 4
    assert cobertura["con_prueba"] == {"numero": 3, "porcentaje": 75.0}
    assert cobertura["cumple"] == {"numero": 2, "porcentaje": 50.0}
    assert cobertura["falla"] == {"numero": 1, "porcentaje": 25.0}
    assert cobertura["sin_prueba"] == {"numero": 1, "porcentaje": 25.0}


@pytest.mark.parametrize("total", [1, 3, 6, 7, 21])
def test_los_porcentajes_suman_100(total):
    ids = [f"REQ-{n:03d}" for n in range(1, total + 1)]
    # Un tercio pasa, un tercio falla y el resto no tiene prueba.
    resultados = [
        _resultado(f"test_{n}", i, "pasa" if n % 3 == 0 else "falla") for n, i in enumerate(ids) if n % 3 != 2
    ]
    cobertura = calcular(_requisitos(*ids), resultados, None)["cobertura"]
    partes = [cobertura[v]["porcentaje"] for v in ("cumple", "falla", "sin_prueba")]
    assert round(sum(partes), 1) == 100.0
    assert round(cobertura["con_prueba"]["porcentaje"] + cobertura["sin_prueba"]["porcentaje"], 1) == 100.0
    assert sum(cobertura[v]["numero"] for v in ("cumple", "falla", "sin_prueba")) == total


def test_sin_requisitos_no_divide_entre_cero():
    cobertura = calcular([], [], None)["cobertura"]
    assert cobertura["requisitos"] == 0
    assert cobertura["con_prueba"] == {"numero": 0, "porcentaje": 0.0}


# --- Trazabilidad (salidas-guardadas) ----------------------------------------


def test_trazabilidad_de_la_herramienta(raiz):
    carpeta = carpeta_de(HERRAMIENTA, raiz)
    ejecutar(carpeta)
    informe = generar(carpeta, raiz)
    assert _fila(informe, "REQ-003") == {
        "id": "REQ-003",
        "veredicto": "falla",
        "elemento_modelo": "VER_003",
        "pruebas": ["test_VER_003"],
    }
    # Marcado sin prueba: sigue enlazado a su requirement def, sin pruebas.
    assert _fila(informe, "REQ-004") == {
        "id": "REQ-004",
        "veredicto": "sin_prueba",
        "elemento_modelo": "REQ_004",
        "pruebas": [],
    }
    assert informe["pruebas_sin_requisito"] == []


def test_trazabilidad_de_la_referencia(raiz):
    carpeta = carpeta_de(REFERENCIA, raiz)
    ejecutar(carpeta)
    informe = generar(carpeta, raiz)
    assert [(f["id"], f["veredicto"], f["elemento_modelo"]) for f in informe["requisitos"]] == [
        ("REQ-001", "cumple", "VerificarEncendido"),
        ("REQ-002", "sin_prueba", None),
        ("REQ-003", "falla", None),
        ("REQ-004", "sin_prueba", None),
    ]
    assert informe["pruebas_sin_requisito"] == ["test_la_telemetria_incluye_power"]


def test_cada_requisito_lleva_solo_los_campos_del_contrato(raiz):
    carpeta = carpeta_de(HERRAMIENTA, raiz)
    ejecutar(carpeta)
    informe = generar(carpeta, raiz)
    assert all(set(f) == {"id", "veredicto", "elemento_modelo", "pruebas"} for f in informe["requisitos"])
    assert json.loads((carpeta / "informe.json").read_text(encoding="utf-8")) == informe


def test_elementos_del_modelo_ignora_los_comentarios():
    modelo = """
        requirement def REQ_001 { doc /* verification def VER_009 { verify requirement REQ_001; } */ }
        requirement def REQ_002;
        // verification def VER_008 { objective { verify requirement REQ_002; } }
        verification def VER_001 {
            subject enchufe : Enchufe;
            objective { verify requirement REQ_001; }
        }
        part def Enchufe;
    """
    requisitos, verificaciones, verifica = elementos_del_modelo(modelo)
    assert requisitos == {"REQ_001", "REQ_002"}
    assert verificaciones == {"VER_001"}
    assert verifica == {"REQ_001": "VER_001"}


def test_verificacion_sin_verify_se_enlaza_por_el_nombre_de_la_prueba():
    modelo = "requirement def REQ_001;\nverification def VER_001 { subject enchufe : Enchufe; }\n"
    resultados = [_resultado("test_VER_001", "REQ-001", "pasa")]
    assert _fila(calcular(_requisitos("REQ-001"), resultados, modelo), "REQ-001")["elemento_modelo"] == "VER_001"


def test_sin_modelo_no_hay_elemento(raiz):
    carpeta = carpeta_de(HERRAMIENTA, raiz)
    (carpeta / "modelo.sysml").unlink()
    ejecutar(carpeta)
    assert {f["elemento_modelo"] for f in generar(carpeta, raiz)["requisitos"]} == {None}


# --- El informe sale solo de la variante correcto ----------------------------


def test_sin_ejecutar_no_hay_informe(raiz):
    with pytest.raises(SinEjecutar):
        generar(carpeta_de(HERRAMIENTA, raiz), raiz)


def test_otra_variante_no_cuenta_para_el_informe(raiz):
    carpeta = carpeta_de(HERRAMIENTA, raiz)
    ejecutar(carpeta, "E01")
    with pytest.raises(SinEjecutar):
        generar(carpeta, raiz)


def test_la_entrada_debe_estar_dentro_de_la_raiz(raiz):
    carpeta = carpeta_de(HERRAMIENTA, raiz)
    ejecutar(carpeta)
    meta = json.loads((carpeta / "meta.json").read_text(encoding="utf-8"))
    meta["entradas"]["requisitos"] = "../fuera.json"
    (carpeta / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(ValueError):
        generar(carpeta, raiz)


# --- Orden python -m req2model.ejecucion -------------------------------------


def test_la_orden_genera_el_informe_con_la_variante_correcto(raiz, capsys):
    assert main([HERRAMIENTA, "--raiz", str(raiz)]) == 0
    informe = json.loads((raiz / "salidas" / HERRAMIENTA / "informe.json").read_text(encoding="utf-8"))
    assert informe["corrida"] == HERRAMIENTA and informe["variante"] == "correcto"
    assert "2 cumple, 1 falla, 1 sin_prueba" in capsys.readouterr().out


def test_la_orden_con_otra_variante_no_toca_el_informe(raiz):
    assert main([HERRAMIENTA, "--raiz", str(raiz)]) == 0
    informe = raiz / "salidas" / HERRAMIENTA / "informe.json"
    antes = informe.read_bytes()
    assert main([HERRAMIENTA, "--variante", "E01", "--raiz", str(raiz)]) == 0
    assert informe.read_bytes() == antes
    assert not (raiz / "salidas" / REFERENCIA / "informe.json").exists()


def test_dos_ejecuciones_dan_el_mismo_informe(raiz):
    informe = raiz / "salidas" / HERRAMIENTA / "informe.json"
    assert main([HERRAMIENTA, "--raiz", str(raiz)]) == 0
    primero = informe.read_bytes()
    assert main([HERRAMIENTA, "--raiz", str(raiz)]) == 0
    assert informe.read_bytes() == primero
