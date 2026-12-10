"""Aplicación FastAPI del backend."""

from collections.abc import Callable
from importlib.metadata import version
from pathlib import Path

from fastapi import APIRouter, FastAPI
from pydantic import BaseModel

from req2model.api.corridas import crear_router
from req2model.api.demo import crear_router_demo
from req2model.ejecucion.corridas import raiz_por_defecto
from req2model.generacion.cliente import ClienteLLM

PREFIJO = "/api"


class Salud(BaseModel):
    estado: str
    version: str


def version_backend() -> str:
    return version("req2model")


def crear_app(raiz: Path | None = None, crear_cliente: Callable[[str], ClienteLLM] | None = None) -> FastAPI:
    """Crea la aplicación. ``raiz`` es la raíz de datos (por defecto ``REQ2MODEL_RAIZ`` o el repositorio).

    ``crear_cliente`` sustituye al cliente del Copilot SDK en la generación de la demo (pruebas).
    """
    app = FastAPI(
        title="req2model-test",
        version=version_backend(),
        openapi_url=f"{PREFIJO}/openapi.json",
        docs_url=f"{PREFIJO}/docs",
        redoc_url=None,
    )
    router = APIRouter(prefix=PREFIJO)

    @router.get("/salud", response_model=Salud, summary="Comprobación de salud")
    def salud() -> Salud:
        return Salud(estado="ok", version=version_backend())

    raiz = (raiz or raiz_por_defecto()).resolve()
    corridas, flujos = crear_router(raiz)
    router.include_router(corridas)
    demo, generaciones = crear_router_demo(raiz, flujos, crear_cliente)
    router.include_router(demo)
    app.state.flujos = flujos
    app.state.generaciones = generaciones
    app.include_router(router)
    return app


app = crear_app()
