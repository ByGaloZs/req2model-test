"""Pruebas de la transformación a pytest y de la orden ``python -m req2model.transformacion``."""

from __future__ import annotations

import ast
import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from broker_memoria import BrokerMemoria, DispositivoJugueteEnchufe

from req2model.transformacion import pasos
from req2model.transformacion.transformar import (
    ErrorDeValidacion,
    generar_pruebas_pytest,
    transformar_descripcion,
)

RAIZ = Path(os.environ.get("REQ2MODEL_RAIZ", Path(__file__).resolve().parents[3]))
EJEMPLO = RAIZ / "ejemplos" / "enchufe.descripcion.json"


@pytest.fixture
def ejemplo() -> dict:
    return copy.deepcopy(json.loads(EJEMPLO.read_text(encoding="utf-8")))


def _hacer_ejemplo_rapido(descripcion: dict) -> dict:
    """Reduce el periodo de ``VER-002`` para que la prueba unitaria termine en milisegundos."""
    copia = copy.deepcopy(descripcion)
    for ver in copia["verificaciones"]:
        for paso in ver["pasos"]:
            if paso["tipo"] == "periodicidad":
                paso["periodo_ms"] = 50
                paso["tolerancia_ms"] = 30
                paso["repeticiones"] = 3
            elif paso["tipo"] == "esperar_mensaje" and paso["tema"] == "tele/enchufe/STATE":
                paso["plazo_ms"] = 500
    return copia


def test_pruebas_generadas_se_recogen_y_son_deterministas(tmp_path, ejemplo):
    primero = generar_pruebas_pytest(ejemplo)
    segundo = generar_pruebas_pytest(ejemplo)
    assert primero == segundo
    ast.parse(primero)

    # REQ-004 está marcado sin_prueba: no genera función de prueba.
    assert "test_VER_001" in primero
    assert "test_VER_002" in primero
    assert "test_VER_003" in primero
    assert "REQ-004" not in primero

    archivo = tmp_path / "test_enchufe.py"
    archivo.write_text(primero, encoding="utf-8")
    proceso = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", str(archivo)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    assert "test_VER_001" in proceso.stdout
    assert "test_VER_002" in proceso.stdout
    assert "test_VER_003" in proceso.stdout


def test_pruebas_generadas_pasan_contra_dispositivo_de_juguete_en_memoria(tmp_path, ejemplo):
    rapido = _hacer_ejemplo_rapido(ejemplo)
    _, ruta_pruebas, _ = transformar_descripcion(rapido, tmp_path)

    broker = BrokerMemoria(permitir_anonimos=False)
    dispositivo = DispositivoJugueteEnchufe(broker, periodo_telemetria_s=0.05)
    try:
        with pasos.usar_fabrica_cliente(broker.fabrica()):
            codigo = pytest.main([str(ruta_pruebas), "-q", "-p", "no:cacheprovider"])
        assert codigo == 0
    finally:
        dispositivo.detener()


def test_genera_plantillas_de_los_nueve_tipos_de_paso(tmp_path, ejemplo):
    ejemplo["temas"].append({"id": "tele_alerta", "tema": "tele/enchufe/ALERTA", "direccion": "salida"})
    ejemplo["requisitos"].extend(
        [
            {"id": "REQ-005", "texto": "No debe publicar alertas sin causa.", "parte": "cliente_mqtt"},
            {"id": "REQ-006", "texto": "Debe publicar Offline al desconectarse.", "parte": "cliente_mqtt"},
            {"id": "REQ-007", "texto": "Debe impedir suplantación.", "parte": "cliente_mqtt"},
        ]
    )
    ejemplo["verificaciones"].extend(
        [
            {
                "id": "VER-005",
                "verifica": "REQ-005",
                "pasos": [{"tipo": "no_llega_mensaje", "tema": "tele/enchufe/ALERTA", "durante_ms": 100}],
            },
            {
                "id": "VER-006",
                "verifica": "REQ-006",
                "pasos": [{"tipo": "last_will", "tema": "tele/enchufe/LWT", "mensaje": "Offline", "plazo_ms": 5000}],
            },
            {
                "id": "VER-007",
                "verifica": "REQ-007",
                "pasos": [{"tipo": "publicar_no_permitido", "tema": "stat/enchufe/POWER", "mensaje": "ON"}],
            },
        ]
    )
    _, ruta_pruebas, _ = transformar_descripcion(ejemplo, tmp_path)
    codigo = ruta_pruebas.read_text(encoding="utf-8")
    ast.parse(codigo)
    for llamada in (
        "pasos.publicar(",
        "pasos.esperar_mensaje(",
        "pasos.no_llega_mensaje(",
        "pasos.comparar_contenido(",
        "pasos.periodicidad(",
        "pasos.last_will(",
        "pasos.conectar_sin_credenciales(",
        "pasos.publicar_no_permitido(",
    ):
        assert llamada in codigo


def test_transformacion_rechaza_descripcion_invalida(tmp_path, ejemplo):
    ejemplo["verificaciones"][0]["pasos"][2]["tema"] = "stat/enchufe/INVENTADO"
    with pytest.raises(ErrorDeValidacion):
        transformar_descripcion(ejemplo, tmp_path)
    assert not (tmp_path / "modelo.sysml").exists()
    assert not (tmp_path / "pruebas").exists()


def test_cli_transformacion_corrida_por_nombre_y_por_ruta(tmp_path, ejemplo):
    nombre = "20261206-1030-enchufe-herramienta-1"
    corrida = tmp_path / "salidas" / nombre
    corrida.mkdir(parents=True)
    (corrida / "descripcion.json").write_text(json.dumps(ejemplo), encoding="utf-8")

    env = {**os.environ, "REQ2MODEL_RAIZ": str(tmp_path)}
    proceso = subprocess.run(
        [sys.executable, "-m", "req2model.transformacion", nombre],
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    assert (corrida / "modelo.sysml").is_file()
    assert (corrida / "pruebas" / "test_enchufe.py").is_file()


def test_cli_transformacion_invalida_no_escribe_archivos(tmp_path, ejemplo):
    corrida = tmp_path / "corrida-invalida"
    corrida.mkdir()
    ejemplo["requisitos"][0]["parte"] = "no_existe"
    (corrida / "descripcion.json").write_text(json.dumps(ejemplo), encoding="utf-8")

    proceso = subprocess.run(
        [sys.executable, "-m", "req2model.transformacion", str(corrida)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proceso.returncode == 1
    assert "parte_no_declarada" in proceso.stderr
    assert not (corrida / "modelo.sysml").exists()
    assert not (corrida / "pruebas").exists()


def test_transformacion_borra_las_pruebas_de_una_transformacion_anterior(tmp_path, ejemplo):
    antigua = tmp_path / "pruebas" / "test_enchufe_viejo.py"
    antigua.parent.mkdir(parents=True)
    antigua.write_text("def test_viejo():\n    assert False\n", encoding="utf-8")

    _, ruta_pruebas, _ = transformar_descripcion(ejemplo, tmp_path)

    assert not antigua.exists()
    assert sorted(p.name for p in (tmp_path / "pruebas").glob("test_*.py")) == [ruta_pruebas.name]


def test_cli_transformacion_usa_el_schema_de_la_raiz_indicada(tmp_path, ejemplo):
    corrida = tmp_path / "salidas" / "corrida"
    corrida.mkdir(parents=True)
    (corrida / "descripcion.json").write_text(json.dumps(ejemplo), encoding="utf-8")

    # Un schema más estricto en la raíz indicada: exige una versión que el ejemplo no tiene.
    schema = json.loads((RAIZ / "schemas" / "descripcion.schema.json").read_text(encoding="utf-8"))
    schema["properties"]["version"] = {"const": "9.9"}
    (tmp_path / "schemas").mkdir()
    (tmp_path / "schemas" / "descripcion.schema.json").write_text(json.dumps(schema), encoding="utf-8")

    env = {k: v for k, v in os.environ.items() if k != "REQ2MODEL_RAIZ"}
    proceso = subprocess.run(
        [sys.executable, "-m", "req2model.transformacion", "corrida", "--raiz", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    assert proceso.returncode == 1, proceso.stdout + proceso.stderr
    assert "/version" in proceso.stderr
    assert not (corrida / "modelo.sysml").exists()
