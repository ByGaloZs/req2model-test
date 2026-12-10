"""Rutas ``/api/demo…``: la demo en vivo (cambio ``demo-en-vivo``, ADR 0003).

La demo vive en ``<raiz>/demo/``, fuera de ``salidas/``: ni la evaluación ni el servicio
``flujo`` la ven. Desde aquí se puede generar una corrida con el LLM (solo si el backend
tiene un token de Copilot), y se ejecuta con las rutas ``/api/corridas/demo-<corrida>…``.
La generación usa el mismo código, modelo y SDK que ``python -m req2model.generacion``.
"""

from __future__ import annotations

import os
import re
import shutil
import threading
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from req2model.ejecucion.corridas import PREFIJO_DEMO, leer_json, listar_demo
from req2model.generacion.cliente import ClienteLLM

from .corridas import EN_CURSO, ERROR, SIN_EJECUTAR, TERMINADO, Flujos, ResumenCorrida, deteccion_de, error_de_la_demo

SIN_GENERAR = "sin_generar"
Rama = Literal["herramienta", "referencia"]
# Las mismas variables, y en el mismo orden, que usa el cliente del Copilot SDK.
VARIABLES_TOKEN = ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
MOTIVO_SIN_TOKEN = (
    "Para generar en vivo, levanta el sistema con COPILOT_GITHUB_TOKEN en el entorno "
    "(source ~/.config/req2model/copilot.env && docker compose up -d --build)."
)
DISPOSITIVO_VALIDO = r"[a-z0-9_-]+"


class ResumenDemo(ResumenCorrida):
    con_error: str = SIN_EJECUTAR
    """Si detecta el error de la demo: ``detectado``, ``no_detectado`` o ``sin_ejecutar``."""


class ErrorDeLaDemo(BaseModel):
    id: str
    requisito: str
    comportamiento: str


class Demo(BaseModel):
    generacion_disponible: bool
    motivo: str | None = None
    """Por qué no se puede generar, si no se puede."""
    enchufe_con_error: ErrorDeLaDemo | None = None
    """Error del enchufe con error de la demo (cambio errores-en-la-web); ``null`` si no hay."""
    corridas: list[ResumenDemo]


class PeticionGenerar(BaseModel):
    dispositivo: str
    rama: Rama


class EstadoGeneracion(BaseModel):
    dispositivo: str
    rama: str
    estado: str
    """``sin_generar``, ``en_curso``, ``terminado`` o ``error``."""
    corrida: str | None = None
    """Identificador ``demo-<corrida>`` de la corrida generada."""
    inicio: str | None = None
    mensaje: str | None = None


class Reinicio(BaseModel):
    borradas: list[str]
    """Corridas de la demo que se han borrado."""


def hay_token() -> bool:
    return any(os.environ.get(v) for v in VARIABLES_TOKEN)


def siguiente_repeticion(demo: Path, fecha: datetime, dispositivo: str, rama: str) -> int:
    """Primer número de repetición libre en ``demo/`` para ese minuto."""
    from req2model.generacion.corrida import nombre_corrida

    n = 1
    while (demo / nombre_corrida(fecha, dispositivo, rama, n)).exists():
        n += 1
    return n


def generar_en_demo(
    raiz: Path, dispositivo: str, rama: str, crear_cliente: Callable[[str], ClienteLLM] | None = None
) -> Path:
    """Genera una corrida con el LLM y la guarda en ``<raiz>/demo/``. Devuelve su carpeta."""
    from req2model.generacion.__main__ import crear_cliente_copilot, modelos_de_la_herramienta, validador_por_defecto
    from req2model.generacion.copilot_sdk import MODELO_POR_DEFECTO
    from req2model.generacion.corrida import guardar
    from req2model.generacion.generar import MAX_INTENTOS, Entradas, generar_herramienta, generar_referencia

    carpeta = raiz / "entradas" / dispositivo
    entradas = Entradas(dispositivo, carpeta / "requisitos.json", carpeta / "contexto.md", raiz)
    schema = raiz / "schemas" / "descripcion.schema.json"
    demo = raiz / "demo"
    fecha = datetime.now().astimezone()
    n = siguiente_repeticion(demo, fecha, dispositivo, rama)
    cliente = (crear_cliente or crear_cliente_copilot)(MODELO_POR_DEFECTO)
    try:
        if rama == "herramienta":
            validar, tipo = validador_por_defecto(schema)
            corrida = generar_herramienta(cliente, validar, entradas, schema, fecha, n, MAX_INTENTOS, tipo)
        else:
            corrida = generar_referencia(cliente, entradas, fecha, n)
            modelos = modelos_de_la_herramienta(raiz / "salidas", dispositivo)
            if modelos and MODELO_POR_DEFECTO not in modelos:
                corrida.extra["aviso_modelo"] = {
                    "modelo_referencia": MODELO_POR_DEFECTO,
                    "modelos_herramienta": sorted(modelos),
                }
        return guardar(corrida, demo, cliente.datos())
    finally:
        cliente.cerrar()


def reiniciar(raiz: Path) -> Reinicio:
    """Borra las corridas de la demo. Solo toca las carpetas de corrida de ``demo/``."""
    borradas = []
    for carpeta in listar_demo(raiz):
        shutil.rmtree(carpeta)
        borradas.append(PREFIJO_DEMO + carpeta.name)
    return Reinicio(borradas=borradas)


class Generaciones:
    """Estado de las generaciones de la demo, por dispositivo y rama. Vive en memoria."""

    def __init__(self, raiz: Path, crear_cliente: Callable[[str], ClienteLLM] | None = None):
        self.raiz = raiz
        self.crear_cliente = crear_cliente
        self._estados: dict[tuple[str, str], EstadoGeneracion] = {}
        self._cerrojo = threading.Lock()

    def estado(self, dispositivo: str, rama: str) -> EstadoGeneracion:
        with self._cerrojo:
            actual = self._estados.get((dispositivo, rama))
        return actual or EstadoGeneracion(dispositivo=dispositivo, rama=rama, estado=SIN_GENERAR)

    def alguna_en_curso(self) -> bool:
        with self._cerrojo:
            return any(e.estado == EN_CURSO for e in self._estados.values())

    def reservar(self, dispositivo: str, rama: str) -> bool:
        with self._cerrojo:
            actual = self._estados.get((dispositivo, rama))
            if actual is not None and actual.estado == EN_CURSO:
                return False
            self._estados[(dispositivo, rama)] = EstadoGeneracion(
                dispositivo=dispositivo, rama=rama, estado=EN_CURSO, inicio=datetime.now().astimezone().isoformat()
            )
            return True

    def generar(self, dispositivo: str, rama: str) -> None:
        """Genera una corrida reservada. Nunca lanza: el fallo queda en el estado."""
        inicio = self.estado(dispositivo, rama).inicio
        try:
            carpeta = generar_en_demo(self.raiz, dispositivo, rama, self.crear_cliente)
        except Exception as e:  # noqa: BLE001 - cualquier fallo (red, token, modelo) se muestra en la web
            nuevo = EstadoGeneracion(dispositivo=dispositivo, rama=rama, estado=ERROR, inicio=inicio, mensaje=str(e))
        else:
            nuevo = EstadoGeneracion(
                dispositivo=dispositivo, rama=rama, estado=TERMINADO, inicio=inicio, corrida=PREFIJO_DEMO + carpeta.name
            )
        with self._cerrojo:
            self._estados[(dispositivo, rama)] = nuevo


def crear_router_demo(
    raiz: Path, flujos: Flujos, crear_cliente: Callable[[str], ClienteLLM] | None = None
) -> tuple[APIRouter, Generaciones]:
    router = APIRouter(prefix="/demo")
    generaciones = Generaciones(raiz, crear_cliente)

    def comprobar_dispositivo(dispositivo: str) -> None:
        if not re.fullmatch(DISPOSITIVO_VALIDO, dispositivo) or not (raiz / "entradas" / dispositivo / "requisitos.json").is_file():
            raise HTTPException(status_code=404, detail=f"No existe el dispositivo {dispositivo!r} en entradas/.")

    @router.get("", response_model=Demo, summary="Corridas de la demo y si se puede generar")
    def demo() -> Demo:
        id_error, _ = error_de_la_demo()
        error = None
        corridas = []
        for c in listar_demo(raiz):
            meta = leer_json(c / "meta.json")
            con_error = SIN_EJECUTAR
            if id_error:
                detectados = {e.id: e for e in deteccion_de(c, raiz).errores}
                if id_error in detectados:
                    con_error = detectados[id_error].estado
            corridas.append(
                ResumenDemo(
                    corrida=PREFIJO_DEMO + c.name,
                    dispositivo=meta["dispositivo"],
                    rama=meta["rama"],
                    fecha=meta["fecha"],
                    tiene_informe=(c / "informe.json").is_file(),
                    con_error=con_error,
                )
            )
        if id_error:
            from req2model.evaluacion.ejecutar import ErrorDeEvaluacion
            from req2model.evaluacion.metricas import catalogo_errores

            try:
                fila = next((e for e in catalogo_errores(raiz, "enchufe") if e["id"] == id_error), None)
            except ErrorDeEvaluacion:
                fila = None
            error = ErrorDeLaDemo(**fila) if fila else ErrorDeLaDemo(id=id_error, requisito="", comportamiento="")
        disponible = hay_token()
        return Demo(
            generacion_disponible=disponible,
            motivo=None if disponible else MOTIVO_SIN_TOKEN,
            enchufe_con_error=error,
            corridas=corridas,
        )

    @router.post(
        "/generar",
        response_model=EstadoGeneracion,
        status_code=202,
        summary="Genera una corrida con el LLM en segundo plano y la guarda en demo/",
    )
    def generar(peticion: PeticionGenerar, tareas: BackgroundTasks) -> EstadoGeneracion:
        comprobar_dispositivo(peticion.dispositivo)
        if not hay_token():
            raise HTTPException(status_code=503, detail=MOTIVO_SIN_TOKEN)
        if not generaciones.reservar(peticion.dispositivo, peticion.rama):
            raise HTTPException(
                status_code=409, detail=f"Ya se está generando una corrida de {peticion.dispositivo} ({peticion.rama})."
            )
        tareas.add_task(generaciones.generar, peticion.dispositivo, peticion.rama)
        return generaciones.estado(peticion.dispositivo, peticion.rama)

    @router.get("/generar/{dispositivo}/{rama}", response_model=EstadoGeneracion, summary="Estado de una generación")
    def estado(dispositivo: str, rama: Rama) -> EstadoGeneracion:
        comprobar_dispositivo(dispositivo)
        return generaciones.estado(dispositivo, rama)

    @router.post("/reiniciar", response_model=Reinicio, summary="Borra las corridas de la demo")
    def reiniciar_demo() -> Reinicio:
        ids = [PREFIJO_DEMO + c.name for c in listar_demo(raiz)]
        if generaciones.alguna_en_curso() or flujos.alguna_en_curso(ids):
            raise HTTPException(status_code=409, detail="Hay una generación o una ejecución de la demo en curso.")
        resultado = reiniciar(raiz)
        flujos.olvidar(ids)
        return resultado

    return router, generaciones
