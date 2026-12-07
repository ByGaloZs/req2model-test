"""Prompts de las dos ramas.

Son texto fijo más los datos de entrada (``requisitos.json`` y ``contexto.md``).
Se guardan tal cual en ``prompts/`` de cada corrida. Si se cambian, cambian las
corridas: no se tocan durante la evaluación con la cerradura.

La rama herramienta recibe el schema de la descripción y no recibe el ejemplo del
enchufe (sería darle la respuesta). La referencia no recibe el schema; recibe un
ejemplo del formato de prueba sobre un dispositivo inventado (una lámpara).
"""

from __future__ import annotations

import json
from pathlib import Path

from .cliente import como_json

PASOS = (
    "estado_previo, publicar, esperar_mensaje, no_llega_mensaje, comparar_contenido, "
    "periodicidad, last_will, conectar_sin_credenciales, publicar_no_permitido"
)

SISTEMA_HERRAMIENTA = """\
Eres un ingeniero de sistemas que modela dispositivos IoT que se comunican por MQTT.

Tu tarea: a partir de los requisitos y del contexto MQTT de un dispositivo, escribir su
descripción estructurada en JSON, que cumpla exactamente el JSON Schema de abajo. La
descripción contiene las partes, los temas MQTT, los mensajes, los estados, los requisitos
y las verificaciones de cada requisito como secuencias de pasos.

Reglas:
- Entrega la descripción SOLO llamando a la herramienta `submit_model` con el argumento
  `descripcion` (el objeto JSON completo). El texto de tu respuesta no se lee como descripción.
- No escribas SysML ni código de pruebas: otras etapas los generan a partir de tu descripción.
- Usa los identificadores de requisito de la entrada (REQ-NNN) y numera las verificaciones
  como VER-NNN.
- Los pasos de una verificación solo pueden ser de estos tipos: {pasos}.
- Si un requisito no se puede verificar con esos pasos, márcalo con `sin_prueba` y un
  `motivo`, y no le pongas verificaciones. No inventes una prueba.
- Declara en `temas` cada tema que uses en un mensaje o en un paso.
- Declara en `partes` cada parte que referencie un requisito.
- Los identificadores no se repiten dentro de cada apartado (`partes`, `temas`, `mensajes`,
  `estados`, `requisitos` y `verificaciones`).
- Todo requisito que no lleve `sin_prueba` debe tener al menos una verificación.
- `estado_previo` solo puede ser el primer paso y debe referenciar un estado declarado.
- Cada `comparar_contenido` debe ir precedido por un `esperar_mensaje` del mismo tema en
  la misma verificación.
- En `formato` de `comparar_contenido`, el valor de la cadena (una vez leído el JSON) es la
  expresión regular de Python tal cual. Escapa cada barra invertida una sola vez: la
  expresión `^\\d+$` se escribe en el JSON como `"^\\\\d+$"`, no como `"^\\\\\\\\d+$"`.
- Si `submit_model` te devuelve errores, corrige la descripción y vuelve a llamar a
  `submit_model` con la descripción completa corregida.

JSON Schema de la descripción:

```json
{schema}
```
"""

USUARIO_HERRAMIENTA = """\
Dispositivo: `{dispositivo}`.

## Requisitos (`requisitos.json`)

```json
{requisitos}
```

## Contexto del dispositivo (`contexto.md`)

{contexto}

Escribe la descripción estructurada y entrégala con `submit_model`.
"""

CORRECCION = """\
La descripción que enviaste con `submit_model` no es válida. Errores (`ruta` es un JSON Pointer \
dentro de la descripción):

```json
{errores}
```

Corrige todos los errores y vuelve a llamar a `submit_model` con la descripción completa.
"""

SIN_SUBMIT = """\
No has llamado a `submit_model`. La descripción solo se acepta como argumento `descripcion` \
de la herramienta `submit_model`; el texto de la respuesta no se lee. Llama ahora a \
`submit_model` con la descripción completa.
"""

SISTEMA_REFERENCIA = """\
Eres un ingeniero de sistemas que modela y prueba dispositivos IoT que se comunican por MQTT.
"""

USUARIO_REFERENCIA = """\
Dispositivo: `{dispositivo}`.

## Requisitos (`requisitos.json`)

```json
{requisitos}
```

## Contexto del dispositivo (`contexto.md`)

{contexto}

## Qué tienes que entregar

1. Un modelo SysML v2 (notación textual) del dispositivo con sus partes, sus requisitos
   y una verificación por cada requisito que se pueda probar (`verification def` con
   `verify` del requisito). Entrégalo en un único bloque de código ```sysml.
2. Un archivo de pruebas pytest que verifique los requisitos contra el dispositivo real
   a través del bróker MQTT, con el formato del ejemplo de abajo. Entrégalo en un único
   bloque de código ```python. Marca cada prueba con
   `@pytest.mark.verifica("REQ-NNN")` indicando el requisito que verifica.

Si un requisito no se puede probar por MQTT, dilo y no escribas una prueba para él.

## Ejemplo del formato de prueba (otro dispositivo)

```python
{ejemplo}
```
"""

EJEMPLO_PRUEBA = '''\
import os
import threading

import paho.mqtt.client as mqtt
import pytest

HOST = os.environ.get("MQTT_HOST", "localhost")
PUERTO = int(os.environ.get("MQTT_PUERTO", "1883"))
CONTRASENA = os.environ.get("MQTT_PRUEBAS_CONTRASENA", "pruebas-prueba-local")


def conectar():
    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    cliente.username_pw_set("pruebas", CONTRASENA)
    cliente.connect(HOST, PUERTO)
    cliente.loop_start()
    return cliente


@pytest.mark.verifica("REQ-007")
def test_la_lampara_confirma_el_brillo():
    recibido = threading.Event()
    cargas = []
    cliente = conectar()

    def al_recibir(_c, _u, mensaje):
        cargas.append(mensaje.payload.decode())
        recibido.set()

    cliente.on_message = al_recibir
    cliente.subscribe("stat/lampara/BRILLO")
    cliente.publish("cmnd/lampara/BRILLO", "50")
    try:
        assert recibido.wait(2.0), "no llegó la confirmación en 2 s"
        assert cargas[0] == "50"
    finally:
        cliente.loop_stop()
        cliente.disconnect()
'''


def _requisitos(ruta: Path) -> str:
    return como_json(json.loads(ruta.read_text(encoding="utf-8")))


def sistema_herramienta(ruta_schema: Path) -> str:
    schema = como_json(json.loads(ruta_schema.read_text(encoding="utf-8")))
    return SISTEMA_HERRAMIENTA.format(pasos=PASOS, schema=schema)


def usuario_herramienta(dispositivo: str, requisitos: Path, contexto: Path) -> str:
    return USUARIO_HERRAMIENTA.format(
        dispositivo=dispositivo,
        requisitos=_requisitos(requisitos),
        contexto=contexto.read_text(encoding="utf-8").strip(),
    )


def correccion(errores: list[dict]) -> str:
    return CORRECCION.format(errores=como_json(errores))


def usuario_referencia(dispositivo: str, requisitos: Path, contexto: Path) -> str:
    return USUARIO_REFERENCIA.format(
        dispositivo=dispositivo,
        requisitos=_requisitos(requisitos),
        contexto=contexto.read_text(encoding="utf-8").strip(),
        ejemplo=EJEMPLO_PRUEBA.strip(),
    )
