"""Pruebas de validación determinista: JSON Schema, reglas de coherencia y CLI."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from req2model.validacion import validar
from req2model.validacion.__main__ import main

RAIZ = Path(os.environ.get("REQ2MODEL_RAIZ", Path(__file__).resolve().parents[3]))
EJEMPLO = RAIZ / "ejemplos" / "enchufe.descripcion.json"


@pytest.fixture
def ejemplo() -> dict:
    return copy.deepcopy(json.loads(EJEMPLO.read_text(encoding="utf-8")))


# --- Schema ------------------------------------------------------------------


def test_ejemplo_del_contrato_es_valido(ejemplo):
    assert validar(ejemplo) == []


def test_schema_rechaza_espera_sin_plazo_y_nombra_el_campo(ejemplo):
    pasos = ejemplo["verificaciones"][0]["pasos"]
    espera = next(p for p in pasos if p["tipo"] == "esperar_mensaje")
    del espera["plazo_ms"]

    errores = validar(ejemplo)
    assert len(errores) == 1
    assert errores[0]["codigo"] == "schema"
    assert errores[0]["ruta"] == "/verificaciones/0/pasos/2"
    assert "plazo_ms" in errores[0]["mensaje"]


def test_schema_rechaza_paso_inventado(ejemplo):
    ejemplo["verificaciones"][0]["pasos"].append({"tipo": "ejecutar_script", "orden": "ls"})
    errores = validar(ejemplo)
    assert errores
    assert all(e["codigo"] == "schema" for e in errores)


def test_schema_rechaza_propiedad_desconocida(ejemplo):
    ejemplo["dispositivo"]["propiedad_inventada"] = True
    errores = validar(ejemplo)
    assert len(errores) == 1
    assert errores[0]["codigo"] == "schema"
    assert errores[0]["ruta"] == "/dispositivo"


def test_error_del_schema_no_evalua_reglas(ejemplo):
    # Fuerza un fallo del schema junto con una violación de regla de coherencia.
    del ejemplo["verificaciones"][0]["pasos"][2]["plazo_ms"]
    ejemplo["requisitos"][0]["parte"] = "parte_inexistente"

    errores = validar(ejemplo)
    assert errores
    assert all(e["codigo"] == "schema" for e in errores)


# --- Reglas de coherencia (un caso por codigo) -------------------------------


@pytest.mark.parametrize(
    ("apartado", "indice"),
    [
        ("partes", 1),
        ("temas", 1),
        ("mensajes", 1),
        ("estados", 1),
        ("requisitos", 1),
        ("verificaciones", 1),
    ],
)
def test_regla_id_duplicado(ejemplo, apartado, indice):
    ejemplo[apartado][indice]["id"] = ejemplo[apartado][0]["id"]
    errores = validar(ejemplo)
    assert any(
        e["codigo"] == "id_duplicado" and e["ruta"] == f"/{apartado}/{indice}/id"
        for e in errores
    )


def test_regla_parte_no_declarada(ejemplo):
    ejemplo["requisitos"][0]["parte"] = "sensor_inventado"
    errores = validar(ejemplo)
    assert errores == [
        {
            "ruta": "/requisitos/0/parte",
            "codigo": "parte_no_declarada",
            "mensaje": errores[0]["mensaje"],
        }
    ]


def test_regla_requisito_no_declarado(ejemplo):
    ejemplo["verificaciones"][0]["verifica"] = "REQ-999"
    errores = validar(ejemplo)
    codigos = {e["codigo"] for e in errores}
    assert "requisito_no_declarado" in codigos
    assert "requisito_sin_verificacion" in codigos


def test_regla_requisito_sin_verificacion(ejemplo):
    ejemplo["requisitos"].append(
        {"id": "REQ-005", "texto": "Debe responder en menos de 1 s.", "parte": "rele"}
    )
    errores = validar(ejemplo)
    assert len(errores) == 1
    assert errores[0]["codigo"] == "requisito_sin_verificacion"
    assert errores[0]["ruta"] == "/requisitos/4"


def test_regla_sin_prueba_con_verificacion(ejemplo):
    ejemplo["verificaciones"].append(
        {
            "id": "VER-004",
            "verifica": "REQ-004",
            "pasos": [{"tipo": "conectar_sin_credenciales"}],
        }
    )
    errores = validar(ejemplo)
    assert errores == [
        {
            "ruta": "/requisitos/3",
            "codigo": "sin_prueba_con_verificacion",
            "mensaje": errores[0]["mensaje"],
        }
    ]


def test_regla_tema_no_declarado_en_paso_y_mensaje(ejemplo):
    ejemplo["mensajes"][0]["tema"] = "cmnd/enchufe/OTRO"
    ejemplo["verificaciones"][0]["pasos"][2]["tema"] = "stat/enchufe/ESTADO"
    ejemplo["verificaciones"][0]["pasos"][0]["pasos"][0]["tema"] = "cmnd/enchufe/DESCONOCIDO"

    errores = validar(ejemplo)
    rutas = {(e["ruta"], e["codigo"]) for e in errores}
    assert ("/mensajes/0/tema", "tema_no_declarado") in rutas
    assert ("/verificaciones/0/pasos/2/tema", "tema_no_declarado") in rutas
    assert ("/verificaciones/0/pasos/0/pasos/0/tema", "tema_no_declarado") in rutas


def test_regla_estado_no_declarado(ejemplo):
    ejemplo["verificaciones"][0]["pasos"][0]["estado"] = "reiniciando"
    errores = validar(ejemplo)
    assert errores == [
        {
            "ruta": "/verificaciones/0/pasos/0/estado",
            "codigo": "estado_no_declarado",
            "mensaje": errores[0]["mensaje"],
        }
    ]


def test_regla_estado_previo_posicion(ejemplo):
    ejemplo["verificaciones"][0]["pasos"].append(
        {
            "tipo": "estado_previo",
            "estado": "apagado",
            "pasos": [{"tipo": "publicar", "tema": "cmnd/enchufe/POWER", "mensaje": "OFF"}],
        }
    )
    errores = validar(ejemplo)
    assert errores == [
        {
            "ruta": "/verificaciones/0/pasos/3",
            "codigo": "estado_previo_posicion",
            "mensaje": errores[0]["mensaje"],
        }
    ]


def test_regla_comparacion_sin_mensaje(ejemplo):
    # Elimina el esperar_mensaje previo en VER-002.
    ejemplo["verificaciones"][1]["pasos"].pop(2)
    errores = validar(ejemplo)
    assert errores == [
        {
            "ruta": "/verificaciones/1/pasos/2",
            "codigo": "comparacion_sin_mensaje",
            "mensaje": errores[0]["mensaje"],
        }
    ]


def test_acumula_varios_errores_y_es_determinista(ejemplo):
    ejemplo["verificaciones"][0]["pasos"][2]["tema"] = "stat/enchufe/INVENTADO"
    ejemplo["requisitos"].append(
        {"id": "REQ-005", "texto": "Debe responder en menos de 1 s."}
    )

    primera = validar(ejemplo)
    segunda = validar(ejemplo)
    assert primera == segunda
    assert {e["codigo"] for e in primera} == {"tema_no_declarado", "requisito_sin_verificacion"}


# --- Orden de línea de comandos ----------------------------------------------


def test_cli_ejemplo_devuelve_lista_vacia_y_cero(capsys):
    codigo = main([str(EJEMPLO)])
    salida = capsys.readouterr().out
    assert codigo == 0
    assert json.loads(salida) == []


def test_cli_invalido_devuelve_uno(tmp_path):
    invalido = tmp_path / "invalido.json"
    datos = json.loads(EJEMPLO.read_text(encoding="utf-8"))
    datos["verificaciones"][0]["pasos"][2]["tema"] = "stat/enchufe/INVENTADO"
    invalido.write_text(json.dumps(datos), encoding="utf-8")

    proceso = subprocess.run(
        [sys.executable, "-m", "req2model.validacion", str(invalido)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proceso.returncode == 1
    errores = json.loads(proceso.stdout)
    assert errores[0]["codigo"] == "tema_no_declarado"


def test_errores_ordenados_por_indice_numerico_y_no_como_texto(ejemplo):
    base = ejemplo["verificaciones"][2]
    ejemplo["verificaciones"] = [
        {**copy.deepcopy(base), "id": f"VER-{n:03d}"} for n in range(1, 12)
    ]
    ejemplo["requisitos"] = [
        {"id": "REQ-003", "texto": "Requisito de prueba."}
    ]
    for v in ejemplo["verificaciones"]:
        v["verifica"] = "REQ-003"
    for indice in (2, 10):
        ejemplo["verificaciones"][indice]["pasos"] = [
            {"tipo": "no_llega_mensaje", "tema": "stat/enchufe/INVENTADO", "durante_ms": 10}
        ]

    rutas = [e["ruta"] for e in validar(ejemplo)]
    assert rutas == [
        "/verificaciones/2/pasos/0/tema",
        "/verificaciones/10/pasos/0/tema",
    ]
