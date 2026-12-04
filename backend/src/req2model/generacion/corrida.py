"""Guardado de una corrida en ``salidas/<corrida>/`` según la spec ``salidas-guardadas``."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from .cliente import DatosLLM, como_json

Rama = Literal["herramienta", "referencia"]
TipoPrompt = Literal["sistema", "usuario", "correccion"]


class CorridaExistente(FileExistsError):
    pass


@dataclass
class Intercambio:
    """Un turno con el LLM: el mensaje enviado y lo que devolvió."""

    tipo: TipoPrompt
    prompt: str
    respuesta: str | None = None
    llamadas: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class Corrida:
    rama: Rama
    dispositivo: str
    fecha: datetime
    repeticion: int
    sistema: str
    intercambios: list[Intercambio]
    intentos: int
    valida: bool | None
    entradas: dict[str, str]
    descripcion: Any = None
    validacion: list[dict[str, Any]] | None = None
    modelo_sysml: str | None = None
    pruebas: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def nombre(self) -> str:
        return nombre_corrida(self.fecha, self.dispositivo, self.rama, self.repeticion)


def nombre_corrida(fecha: datetime, dispositivo: str, rama: Rama, n: int) -> str:
    return f"{fecha:%Y%m%d-%H%M}-{dispositivo}-{rama}-{n}"


def _escribir(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto if texto.endswith("\n") or not texto else texto + "\n", encoding="utf-8")


def guardar(corrida: Corrida, salidas: Path, datos: DatosLLM) -> Path:
    """Escribe la corrida y devuelve su carpeta. Nunca sobrescribe una corrida."""
    if corrida.fecha.tzinfo is None:
        raise ValueError("la fecha de la corrida debe llevar zona horaria")
    carpeta = Path(salidas) / corrida.nombre
    if carpeta.exists():
        raise CorridaExistente(f"ya existe la corrida {carpeta}")
    carpeta.mkdir(parents=True)

    # prompts/: 01-sistema.md, 02-usuario.md, 03-correccion.md…
    mensajes: list[tuple[str, str]] = [("sistema", corrida.sistema)]
    mensajes += [(i.tipo, i.prompt) for i in corrida.intercambios]
    for n, (tipo, texto) in enumerate(mensajes, start=1):
        _escribir(carpeta / "prompts" / f"{n:02d}-{tipo}.md", texto)

    # respuestas/: una por turno, numerada como el prompt que la provocó.
    (carpeta / "respuestas").mkdir()
    for n, intercambio in enumerate(corrida.intercambios, start=2):
        if intercambio.respuesta is not None:
            _escribir(carpeta / "respuestas" / f"{n:02d}-respuesta.md", intercambio.respuesta)
        for k, llamada in enumerate(intercambio.llamadas, start=1):
            sufijo = "" if len(intercambio.llamadas) == 1 else f"-{k}"
            _escribir(
                carpeta / "respuestas" / f"{n:02d}-{llamada['herramienta']}{sufijo}.json",
                como_json(llamada["argumentos"]),
            )

    if corrida.rama == "herramienta":
        _escribir(carpeta / "descripcion.json", como_json(corrida.descripcion))
        _escribir(carpeta / "validacion.json", como_json(corrida.validacion or []))
    if corrida.modelo_sysml is not None:
        _escribir(carpeta / "modelo.sysml", corrida.modelo_sysml)
    if corrida.pruebas is not None:
        _escribir(carpeta / "pruebas" / f"test_{corrida.dispositivo}.py", corrida.pruebas)

    meta = {
        "corrida": corrida.nombre,
        "rama": corrida.rama,
        "dispositivo": corrida.dispositivo,
        "fecha": corrida.fecha.isoformat(timespec="seconds"),
        "llm": {"modelo": datos.modelo, "version": datos.version},
        "sdk": {"nombre": datos.sdk_nombre, "version": datos.sdk_version},
        "entradas": corrida.entradas,
        "intentos": corrida.intentos,
        "valida": corrida.valida,
        **corrida.extra,
    }
    _escribir(carpeta / "meta.json", json.dumps(meta, ensure_ascii=False, indent=2))
    return carpeta
