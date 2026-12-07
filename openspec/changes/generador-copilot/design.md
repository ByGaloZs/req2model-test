# Diseño: generador con el Copilot SDK

## Contexto

Ver `proposal.md`. La arquitectura de `AGENTS.md` y el ADR 0001 no cambian: este cambio solo implementa la etapa 1 (generación, con IA). La validación, la transformación, la ejecución y el informe siguen sin IA y no importan `generacion`. Las specs están en `specs/`.

El código está en `backend/src/req2model/generacion/`:

| Módulo | Qué hace |
|---|---|
| `cliente.py` | Interfaz `ClienteLLM` / `SesionLLM` y el doble `ClienteLLMFalso` |
| `validador_schema.py` | Doble del validador: solo aplica el JSON Schema |
| `prompts.py` | Texto fijo de los prompts de las dos ramas |
| `generar.py` | `submit_model`, bucle de corrección, referencia y extracción de bloques |
| `corrida.py` | Guardado en `salidas/<corrida>/` |
| `copilot_sdk.py` | Cliente real con `microsoft-copilot-sdk` |
| `__main__.py` | Orden `python -m req2model.generacion` |
| `comprobar_sdk.py` | Comprobación de la sesión del SDK sin llamar al LLM |

## Decisiones

### 1. Interfaz síncrona propia delante del SDK

El generador habla con un `ClienteLLM` y no con el SDK. Una *sesión* es una conversación; cada `enviar` es un turno que devuelve el texto en bruto, y durante el turno el cliente ejecuta las herramientas declaradas. Así el bucle se prueba en CI con `ClienteLLMFalso`, sin red ni credenciales. El SDK es asíncrono; `ClienteCopilot` lo envuelve con un `asyncio.Runner` propio. El SDK se importa al crear el cliente real, no al importar el paquete.

### 2. Sesión del SDK restringida a `submit_model`

Configuración comprobada con `microsoft-copilot-sdk` 2.0.7:

- `CopilotClient(mode="empty")`: no activa nada por defecto (sin contexto del entorno, instrucciones personalizadas, memoria ni almacén entre sesiones). `coding-agent` es el modo que se comporta como el Copilot CLI.
- `tools.available_tools = ["custom:submit_model"]`: lista blanca con prefijo de origen (`builtin:`, `mcp:`, `custom:`). Deja fuera todas las herramientas de serie. En la referencia la lista va vacía.
- `submit_model` con `is_terminal=True` y `skip_permission=True`: una llamada termina el turno; no toca nada fuera del proceso.
- `permissions.on_request` rechaza cualquier otra petición de permiso.
- `system_message` en modo `replace`: el prompt de sistema es solo el nuestro, el mismo que se guarda en `prompts/01-sistema.md`.

*Alternativa descartada:* `mode="coding-agent"` con `excluded_tools`. Una lista negra deja pasar herramientas nuevas del runtime; la lista blanca no.

### 3. Un turno es un intento; la corrección es un mensaje nuevo

`submit_model` valida la descripción con el validador inyectado y devuelve los errores al LLM como resultado de la herramienta. Como la herramienta es terminal, el turno acaba ahí y el bucle decide: si hay errores y quedan intentos, envía un mensaje de corrección con los mismos errores. Así cada corrección queda como un archivo de `prompts/` y el número de intentos es exactamente el número de turnos.

Si un turno termina sin llamar a `submit_model`, cuenta como intento fallido con el error `sin_submit_model` y el siguiente mensaje le pide que la use. Si hay varias llamadas en un turno, cuenta la última. El texto libre nunca se toma como descripción.

*Alternativa descartada:* dejar que el LLM reintente dentro del mismo turno (herramienta no terminal). El número de intentos dependería del runtime y las correcciones no quedarían como prompts propios.

### 4. Errores propios de la generación

Además de los errores del validador, `submit_model` puede producir tres errores con el mismo formato (`ruta`, `codigo`, `mensaje`) y ruta vacía: `sin_submit_model`, `sin_descripcion` (falta el argumento) y `json_invalido` (la descripción llega como cadena y no se puede leer). Si la descripción llega como cadena JSON válida, se acepta: algunos modelos serializan así los objetos.

### 5. Validador inyectado y su doble

El bucle recibe una función `validar(descripcion) -> list[error]`. Mientras `validador-y-transformacion` no esté en `main`, se usa `validador_de_schema`, que solo aplica el JSON Schema. En un `oneOf` de pasos, el doble informa de los errores de la forma cuyo `tipo` coincide (por ejemplo, que falta `plazo_ms`) en lugar de "no encaja en ninguna forma". La orden toma `req2model.validacion.validar` si existe y, si no, el doble; el nombre se acuerda con `validador-y-transformacion`.

### 6. Prompts

- La rama herramienta recibe el JSON Schema, los requisitos y el contexto. **No** recibe `ejemplos/enchufe.descripcion.json`: contiene la respuesta para el enchufe y falsearía la evaluación.
- La referencia recibe los mismos requisitos y contexto y un ejemplo del formato de prueba sobre un dispositivo inventado (una lámpara), con la conexión de `contrato-enchufe` (usuario `pruebas`, `MQTT_HOST`, `MQTT_PUERTO`, `MQTT_PRUEBAS_CONTRASENA`) y el marcador `verifica`. No recibe el schema.
- Los prompts son texto fijo en `prompts.py`; no se cambian durante la evaluación con la cerradura.

### 7. Forma de los archivos de la corrida

`salidas-guardadas` fija qué archivos hay; esto concreta su forma para lo que escribe el generador (spec `generacion-descripcion`):

- `respuestas/NN-respuesta.md`: el texto del turno cuyo prompt es `prompts/NN-*.md`.
- `respuestas/NN-submit_model.json`: los argumentos en bruto de la llamada a `submit_model` de ese turno (`-k` si hubo varias).
- `validacion.json`: `[{"intento": n, "errores": [...]}, ...]`, un objeto por intento.
- `meta.json` añade `max_intentos` y `validador` (herramienta: `completo` con `req2model.validacion.validar`, `solo_schema` con el doble), `extraccion` (referencia) y, si hay desajuste de modelo, `aviso_modelo`.

En la rama herramienta el generador no escribe `modelo.sysml` ni `pruebas/`: los escribe la transformación.

### 8. Credenciales y estado del SDK

El modo `empty` exige un directorio de estado propio: `~/.cache/req2model/copilot` (o `REQ2MODEL_COPILOT_HOME`), fuera del repositorio. El token se toma de `COPILOT_GITHUB_TOKEN`, `GH_TOKEN` o `GITHUB_TOKEN`; si no hay ninguno, el SDK usa el usuario con sesión iniciada. El token nunca se escribe en la corrida. Si el SDK no arranca o la cuenta no está autenticada, la orden termina con código 2 sin crear nada.

El token de `gh auth token` no sirve: el estado de autenticación local sale correcto, pero el servicio de Copilot lo rechaza ("Personal Access Tokens are not supported for this endpoint"). Por eso el cliente pide la lista de modelos al arrancar (no llama al LLM): comprueba el token y que el modelo elegido existe en la cuenta antes de generar, y explica el rechazo sin volcar la traza. El token a usar es uno fine-grained con el permiso *Copilot Requests* en `COPILOT_GITHUB_TOKEN`.

`llm.version` es el modelo que el servicio informa en los eventos de uso; si no informa ninguno, el identificador pedido.

### 9. Comprobación sin llamar al LLM

`python -m req2model.generacion.comprobar_sdk` abre una sesión de cada rama y lista las herramientas que el runtime ofrece al modelo (`session.tools.getCurrentMetadata`). Debe salir solo `submit_model` en la herramienta y ninguna en la referencia. No envía mensajes, así que no consume peticiones al modelo.

Con `--modelos` lista los modelos de la cuenta con su identificador, si admiten llamadas a herramientas, la política de la cuenta y el precio por millón de tokens de entrada y de salida (en las unidades del servicio). Lee la respuesta cruda de `models.list`: el SDK 2.0.7 busca `supports.toolCalls`, pero el servicio manda `supports.tool_calls`, y con `list_models()` ningún modelo aparece con herramientas. Marca como utilizables los que admiten herramientas, no están desactivados y no son `auto` (que cambia de modelo en cada petición). Sirve para fijar el modelo de todas las corridas.

### 10. Limitaciones de la comparación entre ramas

La referencia es una IA usada directamente con un prompt simple, como plantea la hipótesis; por eso las dos ramas no reciben la misma ayuda. La herramienta recibe el JSON Schema de la descripción, las reglas del validador y el vocabulario cerrado de pasos, y dispone de un bucle de corrección de hasta tres intentos. La referencia hace una sola petición, sin herramientas, sin validación y sin reintentos, y de su respuesta se extraen sin corregir el primer bloque SysML y el primer bloque Python. Ambas usan el mismo modelo y el mismo SDK. Por tanto, la diferencia que se mida corresponde al enfoque completo (descripción estructurada, validación y reintentos), no al efecto aislado de cada parte. Además, la referencia recibe un ejemplo del formato de prueba con una lámpara, cuyos temas (`cmnd/…`, `stat/…`) se parecen a los del enchufe, y con las convenciones de conexión, lo que la favorece; un prompt mejor o reintentos podrían mejorar su resultado. Los prompts se fijaron antes de las corridas de la evaluación y no se modifican después de ver sus resultados; solo se corrigieron dos fallos detectados en dos corridas de prueba previas, que no se guardaron (decisión 11). La cerradura no se usó durante el desarrollo.

### 11. Correcciones tras las corridas de prueba (tarea 3.4)

Antes de lanzar las corridas de la evaluación se lanzó una corrida de prueba de cada rama con credenciales. Salieron dos fallos que no tenían que ver con la calidad de la respuesta del LLM, sino con los prompts, y se corrigieron antes de generar ninguna corrida de la evaluación. Las dos corridas de prueba no se guardaron en `salidas/`.

- **Contraseña del ejemplo de la referencia.** El ejemplo de prueba usaba `"pruebas"` como contraseña por defecto de `MQTT_PRUEBAS_CONTRASENA`, y el contexto no da la contraseña. Fuera de Docker Compose, 13 de las 15 pruebas de la referencia no podían conectarse al bróker (`Not authorized`), lo que perjudicaba a la referencia por un motivo ajeno a la IA. Ahora el ejemplo usa `pruebas-prueba-local`, el mismo valor por defecto que la biblioteca de pasos de la herramienta.
- **Escapado de las regex en la herramienta.** El LLM escribió la regex de `formato` de `comparar_contenido` escapada dos veces (`\\d` en el JSON), y la prueba de REQ-011 fallaba con el simulador correcto. El prompt de la herramienta ahora explica, con un ejemplo, que la regex se escapa una sola vez. El validador no lo detecta: una cadena con `\d` es una regex válida.

Las dos correcciones ajustan el formato y el entorno, no el contenido de las respuestas, y la primera favorece a la referencia. `tests/generacion/test_generacion_prompts.py` comprueba las dos.

### 12. Corridas del enchufe (tareas 4.1 y 4.2)

Cinco repeticiones por rama con `gpt-6-luna`, los prompts de la decisión 11 y el validador completo:

| Rama | Corridas | Generación |
|---|---|---|
| herramienta | `20261207-1718-enchufe-herramienta-1`, `20261207-1748-enchufe-herramienta-1` a `-4` | Las 5 válidas en el primer intento. Entre 12 y 16 verificaciones y entre 8 y 9 de los 21 requisitos marcados `sin_prueba` |
| referencia | `20261207-1719-enchufe-referencia-1`, `20261207-1751-enchufe-referencia-1` a `-4` | Las 5 con bloque SysML y bloque Python. Entre 14 y 15 pruebas, que cubren entre 14 y 15 requisitos |

Que todas las corridas de la herramienta sean válidas a la primera es un dato para la métrica de validez de la generación del planteamiento. También significa que, con el enchufe, el bucle de corrección no ha llegado a usarse. Si `evaluacion` pide más repeticiones, se añaden con el mismo modelo y los mismos prompts.

## Riesgos y compromisos

- [El SDK 2.x cambia rápido] → Versión exacta en `pyproject.toml`; la configuración está aislada en `copilot_sdk.py` y comprobada por `comprobar_sdk`.
- [El modelo por defecto no está disponible en la cuenta] → `--modelo`. Modelo fijado: `gpt-6-luna` (admite herramientas y es el más barato de los disponibles en la cuenta Pro); todas las corridas de la evaluación, también la referencia, lo usan.
- [El doble del validador no aplica las reglas de coherencia] → Las corridas de la evaluación se lanzan con el validador real en `main`.
- [Las concreciones de la decisión 7 afectan a `informe-web`] → Se avisa a D. Si el equipo las quiere en el contrato, se abre un cambio de `salidas-guardadas` que revisan los cuatro.
