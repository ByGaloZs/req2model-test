"""Cliente real del LLM con el Copilot SDK (``microsoft-copilot-sdk``).

Configuración de la sesión (tarea 1.1 de ``generador-copilot``, comprobada con la
versión 2.0.7 del SDK):

- ``CopilotClient(mode="empty")``: el modo ``empty`` no activa nada por defecto (sin
  contexto del entorno, sin instrucciones personalizadas, sin memoria ni almacén entre
  sesiones). El modo ``coding-agent`` es el que se comporta como el Copilot CLI.
- ``tools={"definitions": [submit_model], "available_tools": ["custom:submit_model"]}``:
  ``available_tools`` es una lista blanca con prefijo de origen (``builtin:``, ``mcp:``,
  ``custom:``). Con solo ``custom:submit_model`` quedan fuera todas las herramientas de
  serie (editar archivos, ejecutar órdenes, subagentes…). En la referencia la lista va
  vacía: ninguna herramienta.
- ``submit_model`` se declara con ``is_terminal=True``: una llamada termina el turno y
  el bucle de ``generar.py`` decide si manda una corrección. ``skip_permission=True``
  porque no toca nada fuera del proceso.
- ``permissions.on_request`` rechaza cualquier otra petición de permiso.
- ``system_message={"mode": "replace", ...}``: el prompt de sistema es solo el nuestro,
  para que las corridas sean reproducibles con lo que se guarda en ``prompts/``.

El SDK es asíncrono; este cliente ofrece la interfaz síncrona de ``ClienteLLM`` con un
``asyncio.Runner`` propio. El SDK se importa al crear el cliente, no al importar el
módulo, para que las pruebas y el pipeline sin credenciales no lo necesiten.
"""

from __future__ import annotations

import asyncio
import json
import os
from importlib import metadata
from pathlib import Path
from typing import Any

from .cliente import DatosLLM, Herramienta, SinCredenciales

PAQUETE_SDK = "microsoft-copilot-sdk"
# Token de GitHub con acceso a Copilot, por orden de preferencia. Sin ninguno, el SDK
# usa el usuario con sesión iniciada. Nunca se guarda en las corridas.
VARIABLES_TOKEN = ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
MODELO_POR_DEFECTO = "claude-sonnet-4.5"
ESPERA_TURNO_S = 600.0


def _herramienta_sdk(h: Herramienta):
    from copilot import Tool
    from copilot.tools import ToolResult

    def manejador(invocacion) -> ToolResult:
        argumentos = invocacion.arguments
        if isinstance(argumentos, str):
            try:
                argumentos = json.loads(argumentos)
            except json.JSONDecodeError:
                argumentos = {"descripcion": argumentos}
        return ToolResult(text_result_for_llm=h.manejador(argumentos or {}), result_type="success")

    return Tool(
        name=h.nombre,
        description=h.descripcion,
        parameters=h.parametros,
        handler=manejador,
        skip_permission=True,
        is_terminal=True,
    )


def _rechazar(_peticion, _invocacion):
    from copilot.rpc import PermissionDecisionReject

    return PermissionDecisionReject(feedback="Esta sesión no permite herramientas de serie.")


def opciones_sesion(modelo: str, sistema: str, herramientas: list[Herramienta]) -> dict[str, Any]:
    """Argumentos de ``create_session``. Se prueban sin red (tarea 2.3)."""
    return {
        "model": modelo,
        "system_message": {"mode": "replace", "content": sistema},
        "tools": {
            "definitions": [_herramienta_sdk(h) for h in herramientas],
            "available_tools": [f"custom:{h.nombre}" for h in herramientas],
        },
        "permissions": {"on_request": _rechazar},
    }


class _SesionCopilot:
    def __init__(self, cliente: ClienteCopilot, sesion) -> None:
        self._cliente = cliente
        self._sesion = sesion
        from copilot.session_events import AssistantUsageData

        def al_evento(evento) -> None:
            if isinstance(evento.data, AssistantUsageData) and getattr(evento.data, "model", None):
                cliente.modelos_servidos.add(evento.data.model)

        sesion.on(al_evento)

    def enviar(self, mensaje: str) -> str:
        evento = self._cliente._ejecutar(self._sesion.send_and_wait(mensaje, timeout=self._cliente.espera))
        if evento is None:
            return ""
        return getattr(evento.data, "content", "") or ""

    def cerrar(self) -> None:
        self._cliente._ejecutar(self._sesion.disconnect())


class ClienteCopilot:
    def __init__(self, modelo: str = MODELO_POR_DEFECTO, espera: float = ESPERA_TURNO_S) -> None:
        try:
            from copilot import CopilotClient
        except ImportError as e:  # pragma: no cover - depende del entorno
            raise SinCredenciales(f"no está instalado {PAQUETE_SDK}") from e
        self.modelo = modelo
        self.espera = espera
        self.modelos_servidos: set[str] = set()
        from copilot import RuntimeConnection

        self._runner = asyncio.Runner()
        # El modo empty exige un directorio de estado propio (no usa ~/.copilot).
        estado = Path(os.environ.get("REQ2MODEL_COPILOT_HOME", Path.home() / ".cache" / "req2model" / "copilot"))
        estado.mkdir(parents=True, exist_ok=True)
        github: dict[str, Any] = {}
        token = next((os.environ[v] for v in VARIABLES_TOKEN if os.environ.get(v)), None)
        if token:
            github["token"] = token
        self._cliente = CopilotClient(
            mode="empty",
            runtime=RuntimeConnection.for_default(base_directory=str(estado)),
            github=github or None,
        )
        try:
            self._ejecutar(self._cliente.start())
            estado = self._ejecutar(self._cliente.get_auth_status())
        except Exception as e:
            self.cerrar()
            raise SinCredenciales(f"no se pudo iniciar el Copilot SDK: {e}") from e
        if not estado.is_authenticated:
            self.cerrar()
            raise SinCredenciales(estado.status_message or "no hay sesión de GitHub Copilot")

    def _ejecutar(self, corrutina):
        return self._runner.run(corrutina)

    def abrir_sesion(self, sistema: str, herramientas: list[Herramienta]) -> _SesionCopilot:
        sesion = self._ejecutar(self._cliente.create_session(**opciones_sesion(self.modelo, sistema, herramientas)))
        return _SesionCopilot(self, sesion)

    def herramientas_de_sesion(self, sistema: str, herramientas: list[Herramienta]) -> list[str]:
        """Nombres de las herramientas que el runtime ofrece al modelo en una sesión nueva.

        No envía ningún mensaje al LLM: sirve para comprobar la configuración (tarea 1.1).
        """

        async def consultar() -> list[str]:
            sesion = await self._cliente.create_session(**opciones_sesion(self.modelo, sistema, herramientas))
            try:
                await sesion.rpc.tools.initialize_and_validate()
                actuales = await sesion.rpc.tools.get_current_metadata()
                return sorted(t.name for t in actuales.tools or [])
            finally:
                await sesion.disconnect()

        return self._ejecutar(consultar())

    def datos(self) -> DatosLLM:
        version = ", ".join(sorted(self.modelos_servidos)) or self.modelo
        return DatosLLM(self.modelo, version, PAQUETE_SDK, metadata.version(PAQUETE_SDK))

    def cerrar(self) -> None:
        try:
            self._ejecutar(self._cliente.stop())
        except Exception:
            pass
        finally:
            self._runner.close()
