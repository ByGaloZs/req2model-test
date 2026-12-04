# salidas-guardadas Specification

## Purpose

Define cómo se guardan en el repositorio las salidas de cada corrida (descripción, modelo, pruebas, prompts, datos del LLM, resultados e informe), para que el pipeline funcione sin credenciales y la evaluación sea reproducible.

## Requirements

### Requirement: Carpeta por corrida
Cada corrida DEBE (MUST) guardarse en `salidas/<corrida>/`, con `<corrida>` de la forma `AAAAMMDD-HHMM-<dispositivo>-<rama>-<n>`, donde `<rama>` es `herramienta` o `referencia` y `<n>` es el número de repetición.

#### Scenario: Dos repeticiones el mismo minuto
- **WHEN** se ejecutan dos repeticiones de la herramienta para el enchufe a las 10:30 del 6 de diciembre
- **THEN** se guardan en `20261206-1030-enchufe-herramienta-1/` y `20261206-1030-enchufe-herramienta-2/`

### Requirement: Metadatos de la corrida
Cada corrida DEBE (MUST) tener `meta.json` con `corrida`, `rama`, `dispositivo`, `fecha` (ISO 8601 con zona), `llm` (`modelo` y `version`), `sdk` (`nombre` y `version`), `entradas` (rutas de requisitos y contexto), `intentos` (número de generaciones) y `valida` (booleano; `null` en la rama referencia).

#### Scenario: Corrida de referencia
- **WHEN** se guarda una corrida de la referencia de IA directa
- **THEN** `meta.json` tiene `"rama": "referencia"` y `"valida": null`, y el mismo `llm.modelo` que las corridas de la herramienta

### Requirement: Artefactos de la corrida
Cada corrida DEBE (MUST) contener `prompts/` (cada mensaje enviado al LLM, en orden, como `01-sistema.md`, `02-usuario.md`, `03-correccion.md`…), `respuestas/` (cada respuesta en bruto), `modelo.sysml` y `pruebas/test_<dispositivo>.py`; la rama herramienta DEBE (MUST) contener además `descripcion.json` y `validacion.json` (lista de errores de cada intento, en el formato de `descripcion-estructurada`).

#### Scenario: Corrida de la herramienta sin credenciales
- **WHEN** se ejecuta el pipeline sin credenciales de Copilot sobre una corrida guardada
- **THEN** usa su `descripcion.json`, `modelo.sysml` y `pruebas/` sin llamar al LLM

### Requirement: Resultados de ejecución
La ejecución de las pruebas de una corrida contra una variante del simulador DEBE (MUST) guardarse en `salidas/<corrida>/resultados/<variante>.json`, con `<variante>` igual a `correcto` o al identificador del error (`E01`…), como una lista de objetos con `prueba` (nombre de la función), `verifica` (`REQ-NNN` o `null` si no se puede determinar) y `resultado` (`pasa`, `falla` o `error`).

#### Scenario: Prueba sin requisito trazado
- **WHEN** una prueba de la referencia no indica qué requisito verifica
- **THEN** su resultado se guarda con `"verifica": null`

### Requirement: Informe de la corrida
Cada corrida ejecutada DEBE (MUST) tener `informe.json` con, para cada requisito de la entrada, `id`, `veredicto` (`cumple`, `falla` o `sin_prueba`), `elemento_modelo` (nombre en `modelo.sysml` o `null`) y `pruebas` (nombres de las funciones que lo verifican).

#### Scenario: Requisito marcado sin prueba
- **WHEN** un requisito lleva `sin_prueba` en la descripción
- **THEN** su veredicto en `informe.json` es `sin_prueba` y su lista de `pruebas` está vacía

### Requirement: Nombres trazables en modelo y pruebas
En la rama herramienta, cada requisito `REQ-NNN` DEBE (MUST) aparecer en `modelo.sysml` como `requirement def REQ_NNN` y cada verificación `VER-NNN` como `verification def VER_NNN` con `verify` del requisito; y en `pruebas/` como la función `test_VER_NNN` con el marcador pytest `@pytest.mark.verifica("REQ-NNN")`.

#### Scenario: Trazabilidad de una prueba
- **WHEN** la ejecución encuentra la función `test_VER_003` con `@pytest.mark.verifica("REQ-003")`
- **THEN** guarda su resultado con `"verifica": "REQ-003"` y el informe enlaza REQ-003 con `VER_003` en el modelo y con `test_VER_003` en las pruebas
