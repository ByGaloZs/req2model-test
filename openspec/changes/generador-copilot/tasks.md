# Tareas

## 1. Preparación

- [ ] 1.1 Comprobar con el SDK `microsoft-copilot-sdk` cómo crear una sesión sin herramientas de serie y con una herramienta propia, y anotar la configuración en un comentario del módulo (máximo medio día); verificar con un script mínimo que lista las herramientas de la sesión.
- [ ] 1.2 Añadir `microsoft-copilot-sdk` con versión exacta a `backend/pyproject.toml` y regenerar `requirements.lock`; verificar con `pip install` en un venv limpio y `pytest` del backend.

## 2. Generación con bucle de corrección

- [ ] 2.1 Definir la interfaz `ClienteLLM` y el **doble** `ClienteLLMFalso`, que devuelve llamadas a `submit_model` preparadas a partir de `ejemplos/enchufe.descripcion.json` (válida y con errores introducidos); verificar con una prueba que el doble reproduce la secuencia configurada.
- [ ] 2.2 Implementar `submit_model` y el bucle con un validador inyectado; usar como **doble** del validador una función que solo aplica `schemas/descripcion.schema.json` y devuelve errores con `ruta`, `codigo` y `mensaje`; verificar con pruebas pytest: válida a la primera, corrección en el segundo intento, intentos agotados y respuesta sin `submit_model`.
- [ ] 2.3 Implementar el cliente real del Copilot SDK con solo `submit_model` disponible; verificar con una prueba que la configuración de la sesión no incluye herramientas de serie (sin llamar a la red).

## 3. Corridas guardadas y referencia

- [ ] 3.1 Guardar la corrida según `salidas-guardadas` (`meta.json`, `prompts/`, `respuestas/`, `descripcion.json`, `validacion.json`); verificar con pruebas que, con el doble, se crea la estructura completa en un directorio temporal.
- [ ] 3.2 Implementar la referencia de IA directa y la extracción de bloques de código; verificar con pruebas sobre respuestas preparadas (con y sin bloque SysML o Python).
- [ ] 3.3 Implementar `python -m req2model.generacion` con sus opciones y el error sin credenciales; verificar con una prueba de la orden sin credenciales y con el doble.

## 4. Corridas reales

- [ ] 4.1 Con credenciales, lanzar una corrida de cada rama para el enchufe con `entradas/enchufe/` y guardarla en `salidas/`; verificar que pasa la prueba de estructura de 3.1 sobre esa carpeta.
- [ ] 4.2 Tras el hito de integración, lanzar las repeticiones de ambas ramas que pida `evaluacion` (mismo modelo) y guardarlas; verificar que `meta.json` de todas tiene el mismo `llm.modelo`.

## Seguimiento del flujo

- Archivar después de `contrato-descripcion`, `validador-y-transformacion` y `simulador-enchufe`, con `main` actualizado.
