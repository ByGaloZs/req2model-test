"""API HTTP del backend (FastAPI). Todas las rutas cuelgan de ``/api``."""

from req2model.api.app import app, crear_app

__all__ = ["app", "crear_app"]
