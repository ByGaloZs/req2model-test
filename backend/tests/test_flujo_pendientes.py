"""``python -m req2model.ejecucion --pendientes``: lo que lanza el comando único (spec ``despliegue``).

Usa las corridas de ejemplo, cuyas pruebas no necesitan bróker, así que la transformación
se sustituye por un doble que no hace nada: la corrida conserva sus pruebas escritas a mano.
"""

import json
import shutil
from pathlib import Path

import pytest
from datos_ejemplo import HERRAMIENTA, REFERENCIA, copiar_datos

from req2model.ejecucion import flujo as modulo_flujo
from req2model.ejecucion.__main__ import main
from req2model.ejecucion.flujo import ErrorDeTransformacion, pendientes

OTRA = "20261206-1040-enchufe-herramienta-2"


@pytest.fixture(autouse=True)
def _sin_transformacion(monkeypatch):
    monkeypatch.setattr(modulo_flujo, "hay_transformacion", lambda: False)


@pytest.fixture
def raiz(tmp_path) -> Path:
    return copiar_datos(tmp_path)


def _otra_corrida(raiz: Path) -> Path:
    """Segunda corrida de la herramienta, copia de la de ejemplo."""
    carpeta = raiz / "salidas" / OTRA
    shutil.copytree(raiz / "salidas" / HERRAMIENTA, carpeta)
    meta = json.loads((carpeta / "meta.json").read_text(encoding="utf-8"))
    (carpeta / "meta.json").write_text(json.dumps({**meta, "corrida": OTRA}), encoding="utf-8")
    return carpeta


def test_pendientes_son_las_de_la_herramienta_sin_informe(raiz):
    assert [c.name for c in pendientes(raiz)] == [HERRAMIENTA]
    (raiz / "salidas" / HERRAMIENTA / "informe.json").write_text("{}", encoding="utf-8")
    assert pendientes(raiz) == []


def test_sin_carpeta_de_salidas_no_hay_pendientes(tmp_path, capsys):
    assert pendientes(tmp_path) == []
    assert main(["--pendientes", "--raiz", str(tmp_path)]) == 0
    assert "no hay corridas" in capsys.readouterr().out


def test_ejecuta_e_informa_las_corridas_pendientes(raiz, capsys):
    assert main(["--pendientes", "--raiz", str(raiz)]) == 0

    herramienta = raiz / "salidas" / HERRAMIENTA
    resultados = json.loads((herramienta / "resultados" / "correcto.json").read_text(encoding="utf-8"))
    assert [r["resultado"] for r in resultados] == ["pasa", "pasa", "falla"]
    informe = json.loads((herramienta / "informe.json").read_text(encoding="utf-8"))
    assert [r["veredicto"] for r in informe["requisitos"]] == ["cumple", "cumple", "falla", "sin_prueba"]
    # La referencia no entra en el comando único: la ejecuta la evaluación.
    referencia = raiz / "salidas" / REFERENCIA
    assert not (referencia / "informe.json").exists()
    assert not (referencia / "resultados").exists()
    salida = capsys.readouterr().out
    assert f"{HERRAMIENTA}: 4 requisitos (2 cumple, 1 falla, 1 sin_prueba)" in salida
    assert "1 de 1 corridas pendientes ya tienen informe" in salida


def test_la_segunda_vez_no_repite_nada(raiz, capsys):
    main(["--pendientes", "--raiz", str(raiz)])
    resultados = raiz / "salidas" / HERRAMIENTA / "resultados" / "correcto.json"
    resultados.unlink()
    capsys.readouterr()

    assert main(["--pendientes", "--raiz", str(raiz)]) == 0
    assert not resultados.exists()
    assert "no hay corridas" in capsys.readouterr().out


def test_una_corrida_que_no_se_puede_ejecutar_no_detiene_a_las_demas(raiz, capsys):
    otra = _otra_corrida(raiz)
    shutil.rmtree(raiz / "salidas" / HERRAMIENTA / "pruebas")

    assert main(["--pendientes", "--raiz", str(raiz)]) == 0

    assert not (raiz / "salidas" / HERRAMIENTA / "informe.json").exists()
    assert (otra / "informe.json").is_file()
    capturado = capsys.readouterr()
    assert f"{HERRAMIENTA}: error:" in capturado.err
    assert "no tiene pruebas" in capturado.err
    assert "1 de 2 corridas pendientes ya tienen informe" in capturado.out


def test_un_error_de_la_transformacion_deja_la_corrida_sin_informe(raiz, monkeypatch, capsys):
    def transformar(carpeta, _raiz):
        raise ErrorDeTransformacion(f"la transformación de {carpeta.name} ha fallado: descripción no válida")

    monkeypatch.setattr(modulo_flujo, "transformar", transformar)
    assert main(["--pendientes", "--raiz", str(raiz)]) == 0
    assert not (raiz / "salidas" / HERRAMIENTA / "informe.json").exists()
    assert "descripción no válida" in capsys.readouterr().err


def test_transforma_cada_corrida_antes_de_ejecutarla(raiz, monkeypatch):
    transformadas = []
    monkeypatch.setattr(modulo_flujo, "transformar", lambda carpeta, _raiz: transformadas.append(carpeta.name))
    _otra_corrida(raiz)
    main(["--pendientes", "--raiz", str(raiz)])
    assert transformadas == [HERRAMIENTA, OTRA]


@pytest.mark.parametrize(
    "argumentos",
    [[], ["--pendientes", HERRAMIENTA], ["--pendientes", "--variante", "E01"]],
    ids=["sin corrida", "con corrida", "con variante"],
)
def test_argumentos_incompatibles(argumentos, capsys):
    with pytest.raises(SystemExit) as salida:
        main(argumentos)
    assert salida.value.code == 2
    assert "--pendientes" in capsys.readouterr().err
