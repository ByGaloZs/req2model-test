"""Interfaz del cliente LLM y su doble.

El generador no habla con el Copilot SDK directamente: usa un ``ClienteLLM``. Así
las pruebas y el CI usan ``ClienteLLMFalso`` (sin red ni credenciales) y las
corridas reales usan ``ClienteCopilot`` (módulo ``copilot_sdk``).

Una *sesión* mantiene la conversación con el LLM. Cada ``enviar`` es un turno: se
manda un mensaje y se devuelve el texto en bruto de la respuesta. Durante el turno
el LLM puede llamar a las herramientas declaradas al abrir la sesión; el cliente
ejecuta sus ``manejador`` y devuelve al LLM el texto que producen.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any, Protocol


class SinCredenciales(RuntimeError):
    """No hay sesión de Copilot disponible para lanzar una generación real."""


@dataclass(frozen=True)
class Herramienta:
    """Herramienta propia que se ofrece al LLM (en este proyecto, solo ``submit_model``)."""

    nombre: str
    descripcion: str
    parametros: dict[str, Any]
    manejador: Callable[[dict[str, Any]], str]


@dataclass(frozen=True)
class DatosLLM:
    """Lo que se guarda en ``meta.json`` sobre el LLM y el SDK."""

    modelo: str
    version: str
    sdk_nombre: str
    sdk_version: str


class SesionLLM(Protocol):
    def enviar(self, mensaje: str) -> str:
        """Envía un mensaje, deja que el LLM use las herramientas y devuelve su texto."""

    def cerrar(self) -> None: ...


class ClienteLLM(Protocol):
    def abrir_sesion(self, sistema: str, herramientas: list[Herramienta]) -> SesionLLM:
        """Abre una sesión cuyo único conjunto de herramientas es ``herramientas``."""

    def datos(self) -> DatosLLM:
        """Modelo, versión del LLM y SDK. Se llama al terminar la corrida."""

    def cerrar(self) -> None: ...


# --- Doble -----------------------------------------------------------------


@dataclass(frozen=True)
class Turno:
    """Respuesta preparada de un turno del doble.

    Si ``llamada`` no es ``None``, el doble llama a la herramienta ``herramienta``
    con esos argumentos antes de devolver ``texto``.
    """

    texto: str = ""
    llamada: dict[str, Any] | None = None
    herramienta: str = "submit_model"


def llamar_submit(descripcion: Any, texto: str = "Envío la descripción.") -> Turno:
    return Turno(texto=texto, llamada={"descripcion": descripcion})


def solo_texto(texto: str) -> Turno:
    return Turno(texto=texto)


@dataclass
class _SesionFalsa:
    cliente: ClienteLLMFalso
    sistema: str
    herramientas: dict[str, Herramienta]
    mensajes: list[str] = field(default_factory=list)
    resultados_herramienta: list[str] = field(default_factory=list)
    cerrada: bool = False

    def enviar(self, mensaje: str) -> str:
        if self.cerrada:
            raise RuntimeError("sesión cerrada")
        self.mensajes.append(mensaje)
        if not self.cliente._turnos:
            raise AssertionError("ClienteLLMFalso: no quedan turnos preparados")
        turno = self.cliente._turnos.pop(0)
        if turno.llamada is not None:
            herramienta = self.herramientas.get(turno.herramienta)
            if herramienta is None:
                raise AssertionError(f"herramienta no disponible: {turno.herramienta}")
            self.resultados_herramienta.append(herramienta.manejador(turno.llamada))
        return turno.texto

    def cerrar(self) -> None:
        self.cerrada = True


class ClienteLLMFalso:
    """Doble del cliente LLM: reproduce una secuencia de turnos preparada.

    Registra las sesiones abiertas para que las pruebas comprueben qué
    herramientas se ofrecieron y qué mensajes se enviaron.
    """

    def __init__(
        self,
        turnos: Iterable[Turno],
        modelo: str = "modelo-falso",
        version: str = "modelo-falso-1",
    ) -> None:
        self._turnos = list(turnos)
        self._modelo = modelo
        self._version = version
        self.sesiones: list[_SesionFalsa] = []

    def abrir_sesion(self, sistema: str, herramientas: list[Herramienta]) -> _SesionFalsa:
        sesion = _SesionFalsa(self, sistema, {h.nombre: h for h in herramientas})
        self.sesiones.append(sesion)
        return sesion

    def datos(self) -> DatosLLM:
        return DatosLLM(self._modelo, self._version, "falso", "0")

    def cerrar(self) -> None:
        pass

    @property
    def turnos_restantes(self) -> int:
        return len(self._turnos)


def como_json(valor: Any) -> str:
    return json.dumps(valor, ensure_ascii=False, indent=2)
