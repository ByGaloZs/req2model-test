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

AYUDA_TOKEN = (
    "El servicio de Copilot no acepta este token. El token de `gh auth token` no sirve: "
    "crea un token fine-grained en https://github.com/settings/personal-access-tokens con el "
    "permiso 'Copilot Requests' y cárgalo con `export COPILOT_GITHUB_TOKEN=...` "
    "(y `unset GH_TOKEN`)."
)


def motivo_rechazo(error: Exception) -> str:
    """Explica un rechazo del servicio de Copilot sin volcar la traza ni las cabeceras."""
    texto = str(error)
    if "not supported for this endpoint" in texto or "third-party user token" in texto:
        return AYUDA_TOKEN
    if '"status":401' in texto or '"status":403' in texto:
        return "El servicio de Copilot rechazó las credenciales (401/403). " + AYUDA_TOKEN
    return f"el servicio de Copilot rechazó la petición: {texto.splitlines()[0][:300]}"


MODELO_POR_DEFECTO = "gpt-6-luna"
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


def describir_modelos(modelos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Resume la respuesta cruda de ``models.list`` para elegir el modelo de las corridas.

    Se lee la respuesta cruda porque el SDK 2.0.7 busca ``supports.toolCalls`` y el servicio
    manda ``supports.tool_calls``: con ``list_models()`` todos los modelos salen sin ese dato.

    ``utilizable`` exige que el modelo admita llamadas a herramientas (sin eso no puede
    usar ``submit_model``), que la política de la cuenta no lo desactive y que no sea
    ``auto``, que elige un modelo distinto en cada petición. El coste se da como precio de
    entrada y de salida por millón de tokens, en las unidades del servicio.
    """
    filas = []
    for m in modelos:
        soporta = (m.get("capabilities") or {}).get("supports") or {}
        herramientas = soporta.get("tool_calls", soporta.get("toolCalls"))
        politica = (m.get("policy") or {}).get("state")
        precios = (m.get("billing") or {}).get("tokenPrices") or {}
        filas.append(
            {
                "id": m["id"],
                "nombre": m.get("name") or m["id"],
                "herramientas": herramientas,
                "politica": politica,
                "precio_entrada": precios.get("inputPrice"),
                "precio_salida": precios.get("outputPrice"),
                "utilizable": bool(herramientas) and politica != "disabled" and m["id"] != "auto",
            }
        )
    return sorted(filas, key=lambda f: (not f["utilizable"], f["id"]))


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
    def __init__(
        self, modelo: str = MODELO_POR_DEFECTO, espera: float = ESPERA_TURNO_S, comprobar_modelo: bool = True
    ) -> None:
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
            self.cuenta = {"login": estado.login, "tipo": estado.auth_type, "host": estado.host}
        except Exception as e:
            self.cerrar()
            raise SinCredenciales(f"no se pudo iniciar el Copilot SDK: {e}") from e
        if not estado.is_authenticated:
            self.cerrar()
            raise SinCredenciales(estado.status_message or "no hay sesión de GitHub Copilot")
        # El estado de autenticación local puede ser correcto aunque el servicio rechace el
        # token: pedir la lista de modelos (no llama al LLM) lo comprueba antes de generar.
        try:
            self.modelos = self.listar_modelos()
        except Exception as e:
            self.cerrar()
            raise SinCredenciales(motivo_rechazo(e)) from e
        if comprobar_modelo and not self.modelos:
            self.cerrar()
            raise SinCredenciales(
                "Copilot no ofrece ningún modelo a esta cuenta con este token; "
                "revisa la cuenta con `python -m req2model.generacion.comprobar_sdk --modelos`"
            )
        if comprobar_modelo and modelo not in {m["id"] for m in self.modelos}:
            self.cerrar()
            raise SinCredenciales(
                f"el modelo {modelo!r} no está disponible en esta cuenta; "
                "consulta los disponibles con `python -m req2model.generacion.comprobar_sdk --modelos`"
            )

    def _ejecutar(self, corrutina):
        return self._runner.run(corrutina)

    def abrir_sesion(self, sistema: str, herramientas: list[Herramienta]) -> _SesionCopilot:
        sesion = self._ejecutar(self._cliente.create_session(**opciones_sesion(self.modelo, sistema, herramientas)))
        return _SesionCopilot(self, sesion)

    def listar_modelos(self) -> list[dict[str, Any]]:
        """Modelos disponibles para la cuenta, sin enviar ningún mensaje al LLM.

        Pide ``models.list`` por la conexión JSON-RPC del SDK (atributo interno, versión
        fijada) para conservar los campos que ``list_models()`` pierde.
        """
        crudo = self._ejecutar(self._cliente._client.request("models.list", {}))
        return describir_modelos(crudo.get("models", []))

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
