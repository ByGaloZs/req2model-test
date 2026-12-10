"""Evaluación de la hipótesis (cambio ``evaluacion``). **Sin IA.**

``ejecutar`` lanza las pruebas de cada corrida contra el simulador correcto y contra cada
error inyectado; el cálculo de las métricas y la decisión van en ``metricas``.
"""

from __future__ import annotations

from .metricas import (
    HIPOTESIS_ACEPTADA,
    HIPOTESIS_RECHAZADA,
    NO_APLICA,
    UMBRAL_PUNTOS,
    calcular_metricas,
    calcular_y_guardar,
    construir_generalizacion,
    decidir_hipotesis,
)

__all__ = [
    "HIPOTESIS_ACEPTADA",
    "HIPOTESIS_RECHAZADA",
    "NO_APLICA",
    "UMBRAL_PUNTOS",
    "calcular_metricas",
    "calcular_y_guardar",
    "construir_generalizacion",
    "decidir_hipotesis",
]
