"""Rutas ``/api/corridas…``: consultar las corridas guardadas y lanzar el flujo sobre una."""

from __future__ import annotations

import os
import re
import threading
from pathlib import Path
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from req2model.ejecucion.corridas import (
    CORRECTO,
    PREFIJO_DEMO,
    VARIANTE,
    CorridaNoEncontrada,
    carpeta_de,
    leer_json,
    listar,
)
from req2model.ejecucion.ejecutar import ejecutar as ejecutar_pruebas
from req2model.ejecucion.flujo import EJECUCION, PASOS, flujo
from req2model.ejecucion.informe import requisitos_de
from req2model.ejecucion.plugin import ERROR as PRUEBA_CON_ERROR
from req2model.ejecucion.plugin import FALLA, PASA

SIN_EJECUTAR, EN_CURSO, TERMINADO, ERROR = "sin_ejecutar", "en_curso", "terminado", "error"
# Paso mientras otra corrida usa el mismo simulador (cambio errores-en-la-web).
ESPERA = "espera"
DETECTADO, NO_DETECTADO = "detectado", "no_detectado"


def error_de_la_demo() -> tuple[str | None, str | None]:
    """El error del enchufe de la demo y el bróker donde está (``None`` si no se ha configurado)."""
    error = os.environ.get("REQ2MODEL_DEMO_ERROR") or None
    host = os.environ.get("REQ2MODEL_DEMO_MQTT_HOST") or None
    return (error, host) if error and VARIANTE.fullmatch(error) and error != CORRECTO else (None, None)


class Dispositivo(BaseModel):
    dispositivo: str
    requisitos: int


class ResumenCorrida(BaseModel):
    corrida: str
    dispositivo: str
    rama: str
    fecha: str
    tiene_informe: bool


class ArchivoDePruebas(BaseModel):
    archivo: str
    contenido: str


class DetalleCorrida(BaseModel):
    meta: dict[str, Any]
    tiene_informe: bool
    requisitos: list[dict[str, Any]]
    validacion: list[dict[str, Any]] | None
    """Errores de cada intento; ``null`` en la rama referencia."""
    modelo: str | None
    pruebas: list[ArchivoDePruebas]


class Respuesta(BaseModel):
    archivo: str
    contenido: str


class Mensaje(BaseModel):
    numero: int
    tipo: str
    """``sistema``, ``usuario`` o ``correccion``: el nombre del archivo, sin número."""
    archivo: str
    contenido: str
    respuestas: list[Respuesta]
    """Lo que respondió el LLM a este mensaje (``respuestas/`` con el mismo número)."""


# prompts/01-sistema.md, 02-usuario.md, 03-correccion.md… (ver salidas/README.md).
ARCHIVO_PROMPT = re.compile(r"(\d+)-([a-z_]+)\.md")


def mensajes_de(carpeta: Path) -> list[Mensaje]:
    """Mensajes enviados al LLM en una corrida, en orden, con sus respuestas no vacías."""
    prompts, respuestas = carpeta / "prompts", carpeta / "respuestas"
    mensajes = []
    for archivo in sorted(prompts.iterdir()) if prompts.is_dir() else []:
        nombre = ARCHIVO_PROMPT.fullmatch(archivo.name)
        if not nombre or not archivo.is_file():
            continue
        suyas = sorted(respuestas.glob(f"{nombre[1]}-*")) if respuestas.is_dir() else []
        mensajes.append(
            Mensaje(
                numero=int(nombre[1]),
                tipo=nombre[2],
                archivo=archivo.name,
                contenido=archivo.read_text(encoding="utf-8"),
                respuestas=[
                    Respuesta(archivo=r.name, contenido=texto)
                    for r in suyas
                    if r.is_file() and (texto := r.read_text(encoding="utf-8")).strip()
                ],
            )
        )
    return sorted(mensajes, key=lambda m: m.numero)


class ErrorInyectado(BaseModel):
    id: str
    requisito: str
    """Requisito que rompe, tal como lo describe ``errores.md``."""
    comportamiento: str
    estado: str
    """``detectado``, ``no_detectado`` o ``sin_ejecutar``."""
    pruebas: list[str]
    """Pruebas que pasan contra ``correcto`` y fallan con este error."""


class Deteccion(BaseModel):
    errores: list[ErrorInyectado]
    ejecutados: int
    detectados: int


def deteccion_de(carpeta: Path, raiz: Path) -> Deteccion:
    """Errores inyectados que detecta una corrida, con la regla de la evaluación (``metricas``)."""
    from req2model.evaluacion.ejecutar import ErrorDeEvaluacion
    from req2model.evaluacion.metricas import catalogo_errores

    dispositivo = leer_json(carpeta / "meta.json").get("dispositivo", "enchufe")
    try:
        catalogo = catalogo_errores(raiz, dispositivo)
    except ErrorDeEvaluacion:
        catalogo = []
    resultados = carpeta / "resultados"
    correcto = resultados / f"{CORRECTO}.json"
    pasan = {r["prueba"] for r in leer_json(correcto) if r.get("resultado") == PASA} if correcto.is_file() else None
    errores = []
    for error in catalogo:
        archivo = resultados / f"{error['id']}.json"
        if pasan is None or not archivo.is_file():
            estado, pruebas = SIN_EJECUTAR, []
        else:
            pruebas = [
                r["prueba"]
                for r in leer_json(archivo)
                if r.get("prueba") in pasan and r.get("resultado") in (FALLA, PRUEBA_CON_ERROR)
            ]
            estado = DETECTADO if pruebas else NO_DETECTADO
        errores.append(ErrorInyectado(**error, estado=estado, pruebas=pruebas))
    return Deteccion(
        errores=errores,
        ejecutados=sum(e.estado != SIN_EJECUTAR for e in errores),
        detectados=sum(e.estado == DETECTADO for e in errores),
    )


class EstadoFlujo(BaseModel):
    corrida: str
    variante: str = CORRECTO
    """``correcto`` o el error de la demo (``E03``…)."""
    estado: str
    """``sin_ejecutar``, ``en_curso``, ``terminado`` o ``error``."""
    paso: str | None = None
    """Paso en curso: ``espera`` (otra corrida usa el simulador), ``transformacion``, ``ejecucion`` o ``informe``."""
    mensaje: str | None = None


class Flujos:
    """Estado de los flujos lanzados desde la API. Vive en memoria: se pierde al reiniciar.

    Cada corrida tiene un estado por variante: ``correcto`` (transformar, ejecutar e
    informar) y, en la demo, el error del enchufe con error (solo ejecutar). Las
    ejecuciones contra un mismo simulador van de una en una (cambio errores-en-la-web).
    """

    def __init__(self, raiz: Path):
        self.raiz = raiz
        self._estados: dict[tuple[str, str], EstadoFlujo] = {}
        self._cerrojo = threading.Lock()
        self._simuladores: dict[str, threading.Lock] = {}

    def estado(self, corrida: str, variante: str = CORRECTO) -> EstadoFlujo:
        with self._cerrojo:
            lanzado = self._estados.get((corrida, variante))
        if lanzado is not None:
            return lanzado
        # Sin flujo lanzado en este arranque: lo guardado dice si ya se ejecutó.
        carpeta = carpeta_de(corrida, self.raiz)
        hecho = carpeta / "informe.json" if variante == CORRECTO else carpeta / "resultados" / f"{variante}.json"
        return EstadoFlujo(corrida=corrida, variante=variante, estado=TERMINADO if hecho.is_file() else SIN_EJECUTAR)

    def reservar(self, corrida: str, variante: str = CORRECTO) -> bool:
        """Marca la corrida como en curso. Devuelve ``False`` si ya lo estaba."""
        with self._cerrojo:
            actual = self._estados.get((corrida, variante))
            if actual is not None and actual.estado == EN_CURSO:
                return False
            paso = PASOS[0] if variante == CORRECTO else EJECUCION
            self._estados[(corrida, variante)] = EstadoFlujo(
                corrida=corrida, variante=variante, estado=EN_CURSO, paso=paso
            )
            return True

    def alguna_en_curso(self, corridas: list[str]) -> bool:
        with self._cerrojo:
            return any(e.estado == EN_CURSO for (c, _), e in self._estados.items() if c in corridas)

    def olvidar(self, corridas: list[str]) -> None:
        """Olvida el estado en memoria de esas corridas, en todas sus variantes (al reiniciar la demo)."""
        with self._cerrojo:
            for clave in [k for k in self._estados if k[0] in corridas]:
                del self._estados[clave]

    def _anotar(
        self, corrida: str, estado: str, paso: str | None = None, mensaje: str | None = None, variante: str = CORRECTO
    ) -> None:
        with self._cerrojo:
            self._estados[(corrida, variante)] = EstadoFlujo(
                corrida=corrida, variante=variante, estado=estado, paso=paso, mensaje=mensaje
            )

    def _simulador(self, variante: str) -> threading.Lock:
        with self._cerrojo:
            return self._simuladores.setdefault(variante, threading.Lock())

    def ejecutar(self, corrida: str, variante: str = CORRECTO, entorno: dict[str, str] | None = None) -> None:
        """Ejecuta el flujo de una corrida reservada. Nunca lanza: el fallo queda en el estado."""

        def anotar(paso: str) -> None:
            self._anotar(corrida, EN_CURSO, paso, variante=variante)

        simulador = self._simulador(variante)
        if not simulador.acquire(blocking=False):
            # Otra corrida usa este simulador: sus pruebas alterarían las de esta.
            anotar(ESPERA)
            simulador.acquire()
        try:
            carpeta = carpeta_de(corrida, self.raiz)
            if variante == CORRECTO:
                flujo(carpeta, self.raiz, anotar)
            else:
                anotar(EJECUCION)
                ejecutar_pruebas(carpeta, variante, entorno=entorno)
        except Exception as e:  # noqa: BLE001 - cualquier fallo se muestra en la web
            self._anotar(corrida, ERROR, mensaje=str(e), variante=variante)
        else:
            self._anotar(corrida, TERMINADO, variante=variante)
        finally:
            simulador.release()


def crear_router(raiz: Path) -> tuple[APIRouter, Flujos]:
    router = APIRouter()
    flujos = Flujos(raiz)

    def carpeta(corrida: str) -> Path:
        try:
            return carpeta_de(corrida, raiz)
        except CorridaNoEncontrada as e:
            raise HTTPException(status_code=404, detail=f"No existe la corrida {corrida!r}.") from e

    @router.get("/dispositivos", response_model=list[Dispositivo], summary="Dispositivos de entradas/")
    def dispositivos() -> list[Dispositivo]:
        entradas = raiz / "entradas"
        archivos = sorted(entradas.glob("*/requisitos.json")) if entradas.is_dir() else []
        return [Dispositivo(dispositivo=a.parent.name, requisitos=len(leer_json(a))) for a in archivos]

    @router.get("/corridas", response_model=list[ResumenCorrida], summary="Corridas guardadas")
    def corridas() -> list[ResumenCorrida]:
        resumenes = []
        for c in listar(raiz):
            meta = leer_json(c / "meta.json")
            resumenes.append(
                ResumenCorrida(
                    corrida=c.name,
                    dispositivo=meta["dispositivo"],
                    rama=meta["rama"],
                    fecha=meta["fecha"],
                    tiene_informe=(c / "informe.json").is_file(),
                )
            )
        return resumenes

    @router.get("/corridas/{corrida}", response_model=DetalleCorrida, summary="Modelo, pruebas y validación")
    def detalle(corrida: str) -> DetalleCorrida:
        c = carpeta(corrida)
        validacion, modelo, pruebas = c / "validacion.json", c / "modelo.sysml", c / "pruebas"
        try:
            requisitos = requisitos_de(c, raiz)
        except (OSError, ValueError, KeyError):
            requisitos = []
        return DetalleCorrida(
            meta=leer_json(c / "meta.json"),
            tiene_informe=(c / "informe.json").is_file(),
            requisitos=requisitos,
            validacion=leer_json(validacion) if validacion.is_file() else None,
            modelo=modelo.read_text(encoding="utf-8") if modelo.is_file() else None,
            pruebas=[
                ArchivoDePruebas(archivo=p.name, contenido=p.read_text(encoding="utf-8"))
                for p in (sorted(pruebas.glob("*.py")) if pruebas.is_dir() else [])
            ],
        )

    @router.get(
        "/corridas/{corrida}/prompts", response_model=list[Mensaje], summary="Mensajes enviados al LLM y sus respuestas"
    )
    def prompts(corrida: str) -> list[Mensaje]:
        return mensajes_de(carpeta(corrida))

    @router.get("/corridas/{corrida}/informe", summary="Informe de la corrida (informe.json)")
    def informe(corrida: str) -> dict[str, Any]:
        archivo = carpeta(corrida) / "informe.json"
        if not archivo.is_file():
            raise HTTPException(
                status_code=404,
                detail=f"La corrida {corrida} todavía no se ha ejecutado: no tiene informe.json. "
                f"Lánzala con POST /api/corridas/{corrida}/ejecutar.",
            )
        return leer_json(archivo)

    @router.post(
        "/corridas/{corrida}/ejecutar",
        response_model=EstadoFlujo,
        status_code=202,
        summary="Transforma, ejecuta e informa en segundo plano",
    )
    def ejecutar(corrida: str, tareas: BackgroundTasks, variante: str = CORRECTO) -> EstadoFlujo:
        c = carpeta(corrida)
        entorno = None
        if variante != CORRECTO:
            # Con error, solo la demo: las corridas de salidas/ son los datos de la evaluación.
            error, host = error_de_la_demo()
            if not corrida.startswith(PREFIJO_DEMO):
                raise HTTPException(
                    status_code=409,
                    detail="Solo las corridas de la demo se ejecutan con error desde la web; "
                    "las de salidas/ se evalúan con python -m req2model.evaluacion ejecutar.",
                )
            if variante != error:
                raise HTTPException(
                    status_code=409,
                    detail=f"El enchufe con error de la demo tiene {error}, no {variante}."
                    if error
                    else "El sistema no tiene enchufe con error para la demo.",
                )
            if not (c / "resultados" / f"{CORRECTO}.json").is_file():
                raise HTTPException(
                    status_code=409, detail="Ejecuta antes la corrida con el enchufe correcto: sin eso no se sabe qué detecta."
                )
            entorno = {"MQTT_HOST": host}
        if not flujos.reservar(corrida, variante):
            raise HTTPException(status_code=409, detail=f"La corrida {corrida} ya se está ejecutando.")
        tareas.add_task(flujos.ejecutar, corrida, variante, entorno)
        return flujos.estado(corrida, variante)

    @router.get("/corridas/{corrida}/estado", response_model=EstadoFlujo, summary="Progreso del flujo")
    def estado(corrida: str, variante: str = CORRECTO) -> EstadoFlujo:
        carpeta(corrida)
        if not VARIANTE.fullmatch(variante):
            raise HTTPException(status_code=422, detail=f"Variante no válida: {variante!r}.")
        return flujos.estado(corrida, variante)

    @router.get(
        "/corridas/{corrida}/errores", response_model=Deteccion, summary="Errores inyectados que detecta la corrida"
    )
    def errores(corrida: str) -> Deteccion:
        return deteccion_de(carpeta(corrida), raiz)

    return router, flujos
