"""Aplicación FastAPI del backend."""

from importlib.metadata import version

from fastapi import APIRouter, FastAPI
from pydantic import BaseModel

PREFIJO = "/api"


class Salud(BaseModel):
    estado: str
    version: str


def version_backend() -> str:
    return version("req2model")


def crear_app() -> FastAPI:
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

    app.include_router(router)
    return app


app = crear_app()
