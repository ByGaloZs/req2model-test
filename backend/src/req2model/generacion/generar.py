"""Las dos ramas de la generación: la herramienta (con bucle) y la referencia de IA directa.

Rama herramienta: el LLM entrega la descripción con ``submit_model``. Cada turno es un
intento. ``submit_model`` valida la descripción con el validador inyectado y devuelve
los errores al LLM; si hay errores, se le envía una corrección (que queda en
``prompts/``) hasta un máximo de intentos. Un turno sin ``submit_model`` cuenta como
intento fallido. El texto libre nunca se toma como descripción.

Rama referencia: una sola petición, sin herramientas, sin validación y sin bucle. Del
texto se extraen el primer bloque SysML y el primer bloque Python, sin corregirlos.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from . import prompts
from .cliente import ClienteLLM, Herramienta, como_json
from .corrida import Corrida, Intercambio
from .validador_schema import Error, Validador

MAX_INTENTOS = 3

PARAMETROS_SUBMIT = {
    "type": "object",
    "additionalProperties": False,
    "required": ["descripcion"],
    "properties": {
        "descripcion": {
            "type": "object",
            "description": "La descripción estructurada completa, conforme al JSON Schema del prompt de sistema.",
        }
    },
}

DESCRIPCION_SUBMIT = (
    "Entrega la descripción estructurada del dispositivo. Es la única forma de entregarla. "
    "Devuelve los errores de validación si los hay; en ese caso, corrige y vuelve a llamarla."
)


@dataclass(frozen=True)
class Entradas:
    dispositivo: str
    requisitos: Path
    contexto: Path
    raiz: Path

    def rutas_relativas(self) -> dict[str, str]:
        def rel(p: Path) -> str:
            try:
                return Path(p).resolve().relative_to(self.raiz.resolve()).as_posix()
            except ValueError:
                return Path(p).as_posix()

        return {"requisitos": rel(self.requisitos), "contexto": rel(self.contexto)}


def _error_sin_submit() -> list[Error]:
    return [
        {
            "ruta": "",
            "codigo": "sin_submit_model",
            "mensaje": "La respuesta no llamó a submit_model; el texto libre no se toma como descripción.",
        }
    ]


def _leer_descripcion(argumentos: dict[str, Any]) -> tuple[Any, list[Error]]:
    """Saca la descripción de los argumentos de ``submit_model``.

    Algunos modelos mandan el objeto como cadena JSON: se acepta si se puede leer.
    """
    if "descripcion" not in argumentos:
        return None, [{"ruta": "", "codigo": "sin_descripcion", "mensaje": "Falta el argumento 'descripcion' de submit_model."}]
    descripcion = argumentos["descripcion"]
    if isinstance(descripcion, str):
        try:
            descripcion = json.loads(descripcion)
        except json.JSONDecodeError as e:
            return descripcion, [{"ruta": "", "codigo": "json_invalido", "mensaje": f"La descripción no es JSON válido: {e}"}]
    return descripcion, []


def submit_model(validador: Validador, envios: list[tuple[dict[str, Any], Any, list[Error]]]):
    """Crea la herramienta ``submit_model``; cada llamada se valida y se anota en ``envios``."""

    def manejador(argumentos: dict[str, Any]) -> str:
        descripcion, errores = _leer_descripcion(argumentos)
        if not errores:
            errores = validador(descripcion)
        envios.append((argumentos, descripcion, errores))
        if not errores:
            return "Descripción válida. Has terminado; no hace falta nada más."
        return "Descripción NO válida. Errores:\n" + como_json(errores)

    return Herramienta("submit_model", DESCRIPCION_SUBMIT, PARAMETROS_SUBMIT, manejador)


COMPLETO = "completo"
SOLO_SCHEMA = "solo_schema"
TIPOS_VALIDADOR = {COMPLETO, SOLO_SCHEMA}


def generar_herramienta(
    cliente: ClienteLLM,
    validador: Validador,
    entradas: Entradas,
    schema: Path,
    fecha: datetime,
    repeticion: int = 1,
    max_intentos: int = MAX_INTENTOS,
    tipo_validador: str = SOLO_SCHEMA,
) -> Corrida:
    """Genera una corrida de la rama herramienta.

    ``tipo_validador`` dice qué validador es ``validador`` y se guarda en ``meta.json``:
    ``completo`` (schema y reglas, ``req2model.validacion.validar``) o ``solo_schema``
    (el doble, que solo aplica el JSON Schema).
    """
    if tipo_validador not in TIPOS_VALIDADOR:
        raise ValueError(f"tipo_validador debe ser uno de {sorted(TIPOS_VALIDADOR)}")
    if max_intentos < 1:
        raise ValueError("max_intentos debe ser al menos 1")
    sistema = prompts.sistema_herramienta(schema)
    envios: list[tuple[dict[str, Any], Any, list[Error]]] = []
    sesion = cliente.abrir_sesion(sistema, [submit_model(validador, envios)])

    intercambios: list[Intercambio] = []
    validacion: list[dict[str, Any]] = []
    descripcion: Any = None
    valida = False
    errores: list[Error] | None = None
    try:
        for intento in range(1, max_intentos + 1):
            if intento == 1:
                tipo, mensaje = "usuario", prompts.usuario_herramienta(entradas.dispositivo, entradas.requisitos, entradas.contexto)
            elif errores and errores[0]["codigo"] == "sin_submit_model":
                tipo, mensaje = "correccion", prompts.SIN_SUBMIT
            else:
                tipo, mensaje = "correccion", prompts.correccion(errores or [])
            envios.clear()
            respuesta = sesion.enviar(mensaje)
            llamadas = [{"herramienta": "submit_model", "argumentos": a} for a, _, _ in envios]
            intercambios.append(Intercambio(tipo, mensaje, respuesta, llamadas))

            if envios:
                _, descripcion, errores = envios[-1]
            else:
                errores = _error_sin_submit()
            validacion.append({"intento": intento, "errores": errores})
            if not errores:
                valida = True
                break
    finally:
        sesion.cerrar()

    return Corrida(
        rama="herramienta",
        dispositivo=entradas.dispositivo,
        fecha=fecha,
        repeticion=repeticion,
        sistema=sistema,
        intercambios=intercambios,
        intentos=len(intercambios),
        valida=valida,
        entradas=entradas.rutas_relativas(),
        descripcion=descripcion,
        validacion=validacion,
        extra={"max_intentos": max_intentos, "validador": tipo_validador},
    )


_BLOQUE = re.compile(r"^[ \t]*```[ \t]*([A-Za-z0-9_+-]*)[^\n]*\n(.*?)^[ \t]*```", re.DOTALL | re.MULTILINE)


def extraer_bloque(texto: str, lenguajes: tuple[str, ...]) -> str | None:
    """Devuelve el contenido del primer bloque de código de alguno de ``lenguajes``."""
    for m in _BLOQUE.finditer(texto or ""):
        if m.group(1).lower() in lenguajes:
            return m.group(2)
    return None


def generar_referencia(
    cliente: ClienteLLM,
    entradas: Entradas,
    fecha: datetime,
    repeticion: int = 1,
) -> Corrida:
    sistema = prompts.SISTEMA_REFERENCIA
    mensaje = prompts.usuario_referencia(entradas.dispositivo, entradas.requisitos, entradas.contexto)
    sesion = cliente.abrir_sesion(sistema, [])
    try:
        respuesta = sesion.enviar(mensaje)
    finally:
        sesion.cerrar()

    modelo = extraer_bloque(respuesta, ("sysml", "sysmlv2"))
    pruebas = extraer_bloque(respuesta, ("python", "py"))
    return Corrida(
        rama="referencia",
        dispositivo=entradas.dispositivo,
        fecha=fecha,
        repeticion=repeticion,
        sistema=sistema,
        intercambios=[Intercambio("usuario", mensaje, respuesta)],
        intentos=1,
        valida=None,
        entradas=entradas.rutas_relativas(),
        modelo_sysml=modelo or "",
        pruebas=pruebas or "",
        extra={"extraccion": {"modelo": modelo is not None, "pruebas": pruebas is not None}},
    )
