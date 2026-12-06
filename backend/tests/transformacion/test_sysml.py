"""Pruebas de generación del modelo SysML v2 y comprobación con sysmlpy."""

from __future__ import annotations

import json
import os
from pathlib import Path

import sysmlpy

from req2model.ejecucion.informe import elementos_del_modelo
from req2model.transformacion.sysml import comprobar_modelo_sysml, generar_modelo_sysml

RAIZ = Path(os.environ.get("REQ2MODEL_RAIZ", Path(__file__).resolve().parents[3]))
EJEMPLO = RAIZ / "ejemplos" / "enchufe.descripcion.json"


def test_sysmlpy_acepta_modelo_minimo_a_mano():
    modelo_minimo = """
    package Minimo {
        part def Dispositivo;
        requirement def REQ_001 {
            doc /* Requisito mínimo de prueba. */
        }
        verification def VER_001 {
            subject dispositivo : Dispositivo;
            objective { verify requirement REQ_001; }
        }
    }
    """
    modelo, errores = sysmlpy.parse(modelo_minimo)
    assert errores == []
    assert modelo is not None
    assert comprobar_modelo_sysml(modelo_minimo) == []


def test_modelo_del_ejemplo_contiene_trazas_y_es_determinista():
    descripcion = json.loads(EJEMPLO.read_text(encoding="utf-8"))
    primero = generar_modelo_sysml(descripcion)
    segundo = generar_modelo_sysml(descripcion)

    assert primero == segundo
    assert comprobar_modelo_sysml(primero) == []

    requisitos, verificaciones, verifica = elementos_del_modelo(primero)
    assert requisitos == {"REQ_001", "REQ_002", "REQ_003", "REQ_004"}
    assert verificaciones == {"VER_001", "VER_002", "VER_003"}
    assert verifica == {
        "REQ_001": "VER_001",
        "REQ_002": "VER_002",
        "REQ_003": "VER_003",
    }
