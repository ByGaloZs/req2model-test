"""Rutas ``/api/corridas…``: consultar las corridas guardadas y lanzar el flujo sobre una."""

from __future__ import annotations

import re
import threading
from pathlib import Path
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from req2model.ejecucion.corridas import CorridaNoEncontrada, carpeta_de, leer_json, listar
from req2model.ejecucion.flujo import PASOS, flujo
from req2model.ejecucion.informe import requisitos_de

SIN_EJECUTAR, EN_CURSO, TERMINADO, ERROR = "sin_ejecutar", "en_curso", "terminado", "error"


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


class EstadoFlujo(BaseModel):
    corrida: str
    estado: str
    """``sin_ejecutar``, ``en_curso``, ``terminado`` o ``error``."""
    paso: str | None = None
    """Paso en curso: ``transformacion``, ``ejecucion`` o ``informe``."""
    mensaje: str | None = None


class Flujos:
    """Estado de los flujos lanzados desde la API. Vive en memoria: se pierde al reiniciar."""

    def __init__(self, raiz: Path):
        self.raiz = raiz
        self._estados: dict[str, EstadoFlujo] = {}
        self._cerrojo = threading.Lock()

    def estado(self, corrida: str) -> EstadoFlujo:
        with self._cerrojo:
            lanzado = self._estados.get(corrida)
        if lanzado is not None:
            return lanzado
        # Sin flujo lanzado en este arranque: el informe guardado dice si ya se ejecutó.
        carpeta = carpeta_de(corrida, self.raiz)
        return EstadoFlujo(corrida=corrida, estado=TERMINADO if (carpeta / "informe.json").is_file() else SIN_EJECUTAR)

    def reservar(self, corrida: str) -> bool:
        """Marca la corrida como en curso. Devuelve ``False`` si ya lo estaba."""
        with self._cerrojo:
            actual = self._estados.get(corrida)
            if actual is not None and actual.estado == EN_CURSO:
                return False
            self._estados[corrida] = EstadoFlujo(corrida=corrida, estado=EN_CURSO, paso=PASOS[0])
            return True

    def alguna_en_curso(self, corridas: list[str]) -> bool:
        with self._cerrojo:
            return any(self._estados.get(c) is not None and self._estados[c].estado == EN_CURSO for c in corridas)

    def olvidar(self, corridas: list[str]) -> None:
        """Olvida el estado en memoria de esas corridas (al reiniciar la demo)."""
        with self._cerrojo:
            for c in corridas:
                self._estados.pop(c, None)

    def _anotar(self, corrida: str, estado: str, paso: str | None = None, mensaje: str | None = None) -> None:
        with self._cerrojo:
            self._estados[corrida] = EstadoFlujo(corrida=corrida, estado=estado, paso=paso, mensaje=mensaje)

    def ejecutar(self, corrida: str) -> None:
        """Ejecuta el flujo de una corrida reservada. Nunca lanza: el fallo queda en el estado."""
        try:
            flujo(carpeta_de(corrida, self.raiz), self.raiz, lambda paso: self._anotar(corrida, EN_CURSO, paso))
        except Exception as e:  # noqa: BLE001 - cualquier fallo se muestra en la web
            self._anotar(corrida, ERROR, mensaje=str(e))
        else:
            self._anotar(corrida, TERMINADO)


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
    def ejecutar(corrida: str, tareas: BackgroundTasks) -> EstadoFlujo:
        carpeta(corrida)
        if not flujos.reservar(corrida):
            raise HTTPException(status_code=409, detail=f"La corrida {corrida} ya se está ejecutando.")
        tareas.add_task(flujos.ejecutar, corrida)
        return flujos.estado(corrida)

    @router.get("/corridas/{corrida}/estado", response_model=EstadoFlujo, summary="Progreso del flujo")
    def estado(corrida: str) -> EstadoFlujo:
        carpeta(corrida)
        return flujos.estado(corrida)

    return router, flujos
