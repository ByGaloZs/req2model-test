"""Escenarios de la spec ``ejecucion-pruebas`` sobre las corridas de ejemplo."""

import json
from pathlib import Path

import pytest
from datos_ejemplo import HERRAMIENTA, REFERENCIA, copiar_datos

from req2model.ejecucion.__main__ import main
from req2model.ejecucion.corridas import CorridaNoEncontrada, carpeta_de, listar
from req2model.ejecucion.ejecutar import SinPruebas, ejecutar


@pytest.fixture
def raiz(tmp_path) -> Path:
    return copiar_datos(tmp_path)


def _archivo_de_pruebas(raiz: Path, corrida: str) -> Path:
    return raiz / "salidas" / corrida / "pruebas" / "test_enchufe.py"


# --- Requirement: Ejecución de una corrida -----------------------------------


def test_escribe_un_resultado_por_prueba(raiz):
    carpeta = carpeta_de(HERRAMIENTA, raiz)
    ejecucion = ejecutar(carpeta)
    esperado = [
        {"prueba": "test_VER_001", "verifica": "REQ-001", "resultado": "pasa"},
        {"prueba": "test_VER_002", "verifica": "REQ-002", "resultado": "pasa"},
        {"prueba": "test_VER_003", "verifica": "REQ-003", "resultado": "falla"},
    ]
    assert ejecucion.resultados == esperado
    assert ejecucion.archivo == carpeta / "resultados" / "correcto.json"
    assert json.loads(ejecucion.archivo.read_text(encoding="utf-8")) == esperado


def test_prueba_que_falla(raiz):
    resultados = ejecutar(carpeta_de(HERRAMIENTA, raiz)).resultados
    assert {r["prueba"]: r["resultado"] for r in resultados}["test_VER_003"] == "falla"


def test_pruebas_que_no_se_pueden_cargar(raiz):
    _archivo_de_pruebas(raiz, REFERENCIA).write_text("def test_rota(:\n    pass\n", encoding="utf-8")
    ejecucion = ejecutar(carpeta_de(REFERENCIA, raiz))
    assert ejecucion.resultados == [{"prueba": "test_enchufe.py", "verifica": None, "resultado": "error"}]
    assert ejecucion.archivo.is_file()


def test_error_al_preparar_una_prueba_es_error_y_no_falla(raiz):
    _archivo_de_pruebas(raiz, HERRAMIENTA).write_text(
        "import pytest\n\n"
        "@pytest.fixture\n"
        "def cliente():\n"
        "    raise ConnectionRefusedError('no hay bróker')\n\n"
        "@pytest.mark.verifica('REQ-001')\n"
        "def test_VER_001(cliente):\n"
        "    pass\n",
        encoding="utf-8",
    )
    resultados = ejecutar(carpeta_de(HERRAMIENTA, raiz)).resultados
    assert resultados == [{"prueba": "test_VER_001", "verifica": "REQ-001", "resultado": "error"}]


def test_la_corrida_solo_recibe_su_archivo_de_resultados(raiz):
    carpeta = carpeta_de(HERRAMIENTA, raiz)
    antes = {p.relative_to(carpeta) for p in carpeta.rglob("*")}
    ejecutar(carpeta)
    nuevos = {p.relative_to(carpeta) for p in carpeta.rglob("*")} - antes
    assert nuevos == {Path("resultados"), Path("resultados/correcto.json")}


def test_corrida_sin_pruebas(raiz):
    carpeta = carpeta_de(HERRAMIENTA, raiz)
    _archivo_de_pruebas(raiz, HERRAMIENTA).unlink()
    with pytest.raises(SinPruebas):
        ejecutar(carpeta)
    assert not (carpeta / "resultados").exists()


# --- Requirement: Trazabilidad desde el marcador -----------------------------


def test_prueba_con_marcador(raiz):
    resultados = ejecutar(carpeta_de(HERRAMIENTA, raiz)).resultados
    assert resultados[0] == {"prueba": "test_VER_001", "verifica": "REQ-001", "resultado": "pasa"}


def test_prueba_sin_marcador_se_guarda_con_null(raiz):
    resultados = ejecutar(carpeta_de(REFERENCIA, raiz)).resultados
    por_prueba = {r["prueba"]: r["verifica"] for r in resultados}
    assert por_prueba == {
        "test_el_enchufe_se_enciende": "REQ-001",
        "test_la_telemetria_incluye_power": None,
        "test_rechaza_conexiones_anonimas": "REQ-003",
    }


@pytest.mark.parametrize("marcador", ['"requisito 1"', '"REQ_001"', "1", '"REQ-001", "REQ-002"', ""])
def test_marcador_que_no_es_un_requisito_se_guarda_con_null(raiz, marcador):
    _archivo_de_pruebas(raiz, REFERENCIA).write_text(
        f"import pytest\n\n@pytest.mark.verifica({marcador})\ndef test_algo():\n    pass\n", encoding="utf-8"
    )
    resultados = ejecutar(carpeta_de(REFERENCIA, raiz)).resultados
    assert resultados == [{"prueba": "test_algo", "verifica": None, "resultado": "pasa"}]


def _prueba_con_marcadores(raiz: Path, marcadores: list[str], cuerpo: str = "pass") -> None:
    decoradores = "".join(f"@pytest.mark.verifica({m})\n" for m in marcadores)
    _archivo_de_pruebas(raiz, REFERENCIA).write_text(
        f"import pytest\n\n{decoradores}def test_algo():\n    {cuerpo}\n", encoding="utf-8"
    )


def test_prueba_que_verifica_dos_requisitos_da_una_entrada_por_requisito(raiz):
    _prueba_con_marcadores(raiz, ['"REQ-003"', '"REQ-020"'], cuerpo="assert False")
    resultados = ejecutar(carpeta_de(REFERENCIA, raiz)).resultados
    assert resultados == [
        {"prueba": "test_algo", "verifica": "REQ-003", "resultado": "falla"},
        {"prueba": "test_algo", "verifica": "REQ-020", "resultado": "falla"},
    ]


def test_marcador_repetido_cuenta_una_vez(raiz):
    _prueba_con_marcadores(raiz, ['"REQ-003"', '"REQ-003"'])
    resultados = ejecutar(carpeta_de(REFERENCIA, raiz)).resultados
    assert resultados == [{"prueba": "test_algo", "verifica": "REQ-003", "resultado": "pasa"}]


def test_marcador_no_valido_junto_a_uno_valido_se_ignora(raiz):
    _prueba_con_marcadores(raiz, ['"requisito 1"', '"REQ-020"'])
    resultados = ejecutar(carpeta_de(REFERENCIA, raiz)).resultados
    assert resultados == [{"prueba": "test_algo", "verifica": "REQ-020", "resultado": "pasa"}]


def test_informe_cuenta_la_prueba_para_los_dos_requisitos():
    from req2model.ejecucion.informe import calcular

    requisitos = [{"id": "REQ-003"}, {"id": "REQ-020"}]
    resultados = [
        {"prueba": "test_algo", "verifica": "REQ-003", "resultado": "pasa"},
        {"prueba": "test_algo", "verifica": "REQ-020", "resultado": "pasa"},
    ]
    informe = calcular(requisitos, resultados, None)
    assert {r["id"]: (r["veredicto"], r["pruebas"]) for r in informe["requisitos"]} == {
        "REQ-003": ("cumple", ["test_algo"]),
        "REQ-020": ("cumple", ["test_algo"]),
    }
    assert informe["pruebas_sin_requisito"] == []


# --- Requirement: Variantes del simulador ------------------------------------


def test_variante_con_error_no_toca_el_resultado_correcto(raiz):
    carpeta = carpeta_de(HERRAMIENTA, raiz)
    correcto = ejecutar(carpeta).archivo
    contenido = correcto.read_bytes()
    con_error = ejecutar(carpeta, "E02").archivo
    assert con_error == carpeta / "resultados" / "E02.json"
    assert correcto.read_bytes() == contenido
    assert sorted(p.name for p in (carpeta / "resultados").iterdir()) == ["E02.json", "correcto.json"]


@pytest.mark.parametrize("variante", ["", "e02", "E2", "correcto.json", "../fuera"])
def test_variante_no_valida(raiz, variante):
    with pytest.raises(ValueError):
        ejecutar(carpeta_de(HERRAMIENTA, raiz), variante)


# --- Corridas guardadas -------------------------------------------------------


def test_listar_devuelve_las_corridas_guardadas(raiz):
    (raiz / "salidas" / "no-es-una-corrida").mkdir()
    assert [c.name for c in listar(raiz)] == [HERRAMIENTA, REFERENCIA]
    assert listar(raiz / "no-existe") == []


@pytest.mark.parametrize("nombre", ["no-existe", "../entradas", "20261206-1030-enchufe-herramienta-9", ""])
def test_corrida_no_encontrada(raiz, nombre):
    with pytest.raises(CorridaNoEncontrada):
        carpeta_de(nombre, raiz)


# --- Orden python -m req2model.ejecucion -------------------------------------


def test_la_orden_no_se_interrumpe_si_una_prueba_falla(raiz, capsys):
    assert main([HERRAMIENTA, "--raiz", str(raiz)]) == 0
    assert (raiz / "salidas" / HERRAMIENTA / "resultados" / "correcto.json").is_file()
    assert "2 pasa, 1 falla" in capsys.readouterr().out


def test_la_orden_con_variante(raiz):
    assert main([REFERENCIA, "--variante", "E01", "--raiz", str(raiz)]) == 0
    assert (raiz / "salidas" / REFERENCIA / "resultados" / "E01.json").is_file()


def test_la_orden_con_una_corrida_que_no_existe(raiz, capsys):
    assert main(["20261206-1030-enchufe-herramienta-9", "--raiz", str(raiz)]) == 1
    assert "no existe la corrida" in capsys.readouterr().err


def test_la_orden_usa_req2model_raiz(raiz, monkeypatch):
    monkeypatch.setenv("REQ2MODEL_RAIZ", str(raiz))
    assert main([HERRAMIENTA]) == 0
    assert (raiz / "salidas" / HERRAMIENTA / "resultados" / "correcto.json").is_file()
