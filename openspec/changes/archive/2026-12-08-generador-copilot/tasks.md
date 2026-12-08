# Tareas

## 1. Preparación

- [x] 1.1 Comprobar con el SDK `microsoft-copilot-sdk` cómo crear una sesión sin herramientas de serie y con una herramienta propia, y anotar la configuración en un comentario del módulo y en `design.md` (máximo medio día); verificar con `python -m req2model.generacion.comprobar_sdk`, que lista las herramientas de la sesión sin llamar al LLM.
- [x] 1.2 Añadir `microsoft-copilot-sdk` con versión exacta a `backend/pyproject.toml` y regenerar `requirements.lock`; verificar con `pip install` en un venv limpio y `pytest` del backend.
- [x] 1.3 Listar los modelos de la cuenta con `python -m req2model.generacion.comprobar_sdk --modelos` (herramientas, política y precio por millón de tokens), comprobar al arrancar el cliente que el servicio acepta el token y que el modelo pedido está en la cuenta, y fijar `gpt-6-luna` como modelo de todas las corridas; verificar con las pruebas de `tests/generacion/test_generacion_modelos.py` (sin red) y con `comprobar_sdk` con credenciales.

## 2. Generación con bucle de corrección

- [x] 2.1 Definir la interfaz `ClienteLLM` y el **doble** `ClienteLLMFalso`, que devuelve llamadas a `submit_model` preparadas a partir de `ejemplos/enchufe.descripcion.json` (válida y con errores introducidos); verificar con una prueba que el doble reproduce la secuencia configurada.
- [x] 2.2 Implementar `submit_model` y el bucle con un validador inyectado; usar como **doble** del validador una función que solo aplica `schemas/descripcion.schema.json` y devuelve errores con `ruta`, `codigo` y `mensaje`; verificar con pruebas pytest: válida a la primera, corrección en el segundo intento, intentos agotados y respuesta sin `submit_model`.
- [x] 2.3 Implementar el cliente real del Copilot SDK con solo `submit_model` disponible; verificar con una prueba que la configuración de la sesión no incluye herramientas de serie (sin llamar a la red).

## 3. Corridas guardadas y referencia

- [x] 3.1 Guardar la corrida según `salidas-guardadas` (`meta.json`, `prompts/`, `respuestas/`, `descripcion.json`, `validacion.json`); verificar con pruebas que, con el doble, se crea la estructura completa en un directorio temporal.
- [x] 3.2 Implementar la referencia de IA directa y la extracción de bloques de código; verificar con pruebas sobre respuestas preparadas (con y sin bloque SysML o Python).
- [x] 3.3 Implementar `python -m req2model.generacion` con sus opciones y el error sin credenciales; verificar con una prueba de la orden sin credenciales y con el doble.
- [x] 3.4 Corregir los prompts tras las primeras corridas de prueba con credenciales (no guardadas): en el ejemplo de la referencia, la contraseña de pruebas por defecto pasa a ser la de la biblioteca de pasos (`pruebas-prueba-local`), porque con `pruebas` sus pruebas no podían conectarse al bróker; en el prompt de la herramienta, se explica que la regex de `formato` se escapa una sola vez en el JSON, porque el LLM la escapó dos veces y la prueba de REQ-011 fallaba con el simulador correcto; verificar con `tests/generacion/test_generacion_prompts.py`.

## 4. Corridas reales

- [x] 4.1 Con credenciales, lanzar una corrida de cada rama para el enchufe con `entradas/enchufe/` y guardarla en `salidas/`; verificar que pasa la prueba de estructura de 3.1 sobre esa carpeta. Hecho: `20261207-1718-enchufe-herramienta-1` y `20261207-1719-enchufe-referencia-1`.
- [x] 4.2 Tras el hito de integración, lanzar las repeticiones de ambas ramas que pida `evaluacion` (mismo modelo) y guardarlas; verificar que `meta.json` de todas tiene el mismo `llm.modelo`. Hecho: 5 repeticiones por rama con `gpt-6-luna` (la de 4.1 y `20261207-1748-enchufe-herramienta-1` a `-4`, `20261207-1751-enchufe-referencia-1` a `-4`); si `evaluacion` pide más, se añaden con el mismo modelo y los mismos prompts.

## Seguimiento del flujo

- Archivar después de `contrato-descripcion`, `validador-y-transformacion` y `simulador-enchufe`, con `main` actualizado.
