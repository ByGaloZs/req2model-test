"""Aplicación FastAPI del backend."""

from importlib.metadata import version
from pathlib import Path

from fastapi import APIRouter, FastAPI
from pydantic import BaseModel

from req2model.api.corridas import crear_router
from req2model.ejecucion.corridas import raiz_por_defecto

PREFIJO = "/api"


class Salud(BaseModel):
    estado: str
    version: str


def version_backend() -> str:
    return version("req2model")


def crear_app(raiz: Path | None = None) -> FastAPI:
    """Crea la aplicación. ``raiz`` es la raíz de datos (por defecto ``REQ2MODEL_RAIZ`` o el repositorio)."""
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

    corridas, flujos = crear_router((raiz or raiz_por_defecto()).resolve())
    router.include_router(corridas)
    app.state.flujos = flujos
    app.include_router(router)
    return app


app = crear_app()
