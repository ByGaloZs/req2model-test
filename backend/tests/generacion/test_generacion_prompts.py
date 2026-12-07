"""Contenido de los prompts que se ha corregido tras las primeras corridas reales (tarea 3.4)."""

import json
import re

from conftest import SCHEMA

from req2model.generacion import prompts
from req2model.transformacion.pasos import DEFAULT_CONTRASENA_PRUEBAS


def test_el_ejemplo_de_la_referencia_usa_la_contrasena_de_pruebas_por_defecto():
    """Sin MQTT_PRUEBAS_CONTRASENA, las pruebas de la referencia deben poder conectarse igual
    que las de la herramienta: el valor por defecto del ejemplo es el de la biblioteca de pasos."""
    esperado = f'os.environ.get("MQTT_PRUEBAS_CONTRASENA", "{DEFAULT_CONTRASENA_PRUEBAS}")'
    assert esperado in prompts.EJEMPLO_PRUEBA


def test_el_prompt_de_la_herramienta_explica_el_escapado_de_formato():
    """El ejemplo correcto del prompt, leído como JSON, es una regex que funciona; el incorrecto no."""
    texto = prompts.sistema_herramienta(SCHEMA)
    linea = next(l for l in texto.splitlines() if "se escribe en el JSON como" in l)
    correcto, incorrecto = re.findall(r'`("[^`]*")`', linea)
    assert re.fullmatch(json.loads(correcto), "123")
    assert not re.fullmatch(json.loads(incorrecto), "123")
