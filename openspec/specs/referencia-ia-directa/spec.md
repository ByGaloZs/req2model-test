# referencia-ia-directa Specification

## Purpose

Genera la referencia de comparación de la hipótesis: la misma IA, con el mismo modelo y el mismo SDK, produce directamente el modelo SysML v2 y las pruebas, sin descripción estructurada, sin validación, sin bucle de corrección y sin herramientas.

## Requirements

### Requirement: Mismas condiciones que la herramienta
La referencia DEBE (MUST) usar el mismo SDK, el mismo modelo del LLM y los mismos `requisitos.json` y `contexto.md` que la rama herramienta, más un ejemplo del formato de prueba pytest, y NO DEBE (MUST NOT) recibir el schema de la descripción.

#### Scenario: Modelo distinto
- **WHEN** se lanza la referencia con un `--modelo` diferente al de las corridas de la herramienta que se van a comparar
- **THEN** la orden avisa del desajuste y lo registra en `meta.json` como `"aviso_modelo": {"modelo_referencia": ..., "modelos_herramienta": [...]}`

#### Scenario: Sin el ejemplo del enchufe
- **WHEN** se construyen los prompts de cualquiera de las dos ramas
- **THEN** no incluyen `ejemplos/enchufe.descripcion.json`; el ejemplo de prueba de la referencia es de un dispositivo inventado

### Requirement: Generación directa sin ayudas
La referencia DEBE (MUST) hacer una sola petición, sin herramientas disponibles, sin validación y sin bucle de corrección.

#### Scenario: Una sola respuesta
- **WHEN** se ejecuta una corrida de la referencia
- **THEN** `prompts/` y `respuestas/` contienen un único intercambio y `meta.json` tiene `"intentos": 1`

### Requirement: Extracción del modelo y las pruebas
De la respuesta DEBEN (MUST) extraerse el primer bloque de código SysML a `modelo.sysml` y el primer bloque Python a `pruebas/test_<dispositivo>.py`, sin corregirlos; si falta alguno, el archivo se crea vacío y se registra en `meta.json`.

#### Scenario: Respuesta sin bloque Python
- **WHEN** la respuesta del LLM no contiene ningún bloque de código Python
- **THEN** `pruebas/test_enchufe.py` queda vacío y `meta.json` incluye `"extraccion": {"modelo": true, "pruebas": false}`
