"""Etapa 3: transformación. **Sin IA.**

Genera con plantillas fijas el modelo SysML v2 (``verification def`` / ``verify``)
y las pruebas pytest a partir de la descripción validada.
"""

from __future__ import annotations

from .sysml import comprobar_modelo_sysml, generar_modelo_sysml
from .transformar import (
    ErrorDeValidacion,
    generar_pruebas_pytest,
    transformar_corrida,
    transformar_descripcion,
)

__all__ = [
    "ErrorDeValidacion",
    "comprobar_modelo_sysml",
    "generar_modelo_sysml",
    "generar_pruebas_pytest",
    "transformar_corrida",
    "transformar_descripcion",
]
