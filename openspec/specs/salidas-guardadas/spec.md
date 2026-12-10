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
La ejecución de las pruebas de una corrida contra una variante del simulador DEBE (MUST) guardarse en `salidas/<corrida>/resultados/<variante>.json`, con `<variante>` igual a `correcto` o al identificador del error (`E01`…), como una lista de objetos con `prueba` (nombre de la función), `verifica` (`REQ-NNN` o `null` si no se puede determinar) y `resultado` (`pasa`, `falla` o `error`). Una prueba que verifica varios requisitos DEBE (MUST) guardarse como una entrada por requisito, sin repetirlos, todas con el mismo `prueba` y `resultado`.

#### Scenario: Prueba sin requisito trazado
- **WHEN** una prueba de la referencia no indica qué requisito verifica
- **THEN** su resultado se guarda con `"verifica": null`

#### Scenario: Prueba que verifica dos requisitos
- **WHEN** la prueba `test_cliente_anonimo_no_puede_conectarse` lleva `@pytest.mark.verifica("REQ-003")` y `@pytest.mark.verifica("REQ-020")` y pasa
- **THEN** se guardan dos entradas, una con `"verifica": "REQ-003"` y otra con `"verifica": "REQ-020"`, ambas con `"resultado": "pasa"`, y el informe cuenta la prueba para los dos requisitos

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

### Requirement: Forma de la validación guardada
En la rama herramienta, `validacion.json` DEBE (MUST) ser una lista con un objeto `{"intento": n, "errores": [...]}` por intento, en orden, con los errores en el formato de `descripcion-estructurada` y la lista vacía en el intento válido. Los errores que produce la generación y no el validador (`sin_submit_model`, `sin_descripcion`, `json_invalido`) DEBEN (MUST) llevar `ruta` vacía.

#### Scenario: Validación con corrección
- **WHEN** el primer envío tiene un error `tema_no_declarado` y el segundo es válido
- **THEN** `validacion.json` tiene dos objetos, `{"intento": 1, ...}` con ese error y `{"intento": 2, "errores": []}`, y `meta.json` tiene `"intentos": 2`

#### Scenario: Turno sin submit_model
- **WHEN** el LLM responde un turno solo con texto
- **THEN** el objeto de ese intento tiene un error con `"codigo": "sin_submit_model"` y `"ruta": ""`

### Requirement: Nombres de las respuestas guardadas
En `respuestas/`, el texto del turno cuyo prompt es `prompts/NN-*.md` DEBE (MUST) guardarse en `NN-respuesta.md`, y los argumentos en bruto de cada llamada a una herramienta en ese turno en `NN-<herramienta>.json`, o `NN-<herramienta>-k.json` si hubo varias.

#### Scenario: Turno con submit_model
- **WHEN** el turno del prompt `02-usuario.md` responde con texto y una llamada a `submit_model`
- **THEN** `respuestas/` contiene `02-respuesta.md` con el texto y `02-submit_model.json` con los argumentos

#### Scenario: Referencia
- **WHEN** se guarda una corrida de la referencia
- **THEN** `respuestas/` contiene solo `02-respuesta.md`

### Requirement: Campos opcionales de los metadatos
Además de los campos obligatorios, `meta.json` PUEDE (MAY) incluir solo estos: `max_intentos` y `validador` (rama herramienta; `validador` es obligatorio según el requisito siguiente), `extraccion` (rama referencia, `{"modelo": bool, "pruebas": bool}`) y `aviso_modelo` (rama referencia, cuando su modelo no coincide con el de las corridas de la herramienta). Cualquier otro campo DEBE (MUST) añadirse con un cambio del contrato.

#### Scenario: Máximo de intentos
- **WHEN** se guarda una corrida de la herramienta lanzada con un máximo de 3 intentos
- **THEN** `meta.json` incluye `"max_intentos": 3`

#### Scenario: Extracción de la referencia
- **WHEN** la respuesta de la referencia tiene bloque SysML pero no bloque Python
- **THEN** `meta.json` incluye `"extraccion": {"modelo": true, "pruebas": false}`

#### Scenario: Referencia con otro modelo
- **WHEN** la referencia usa el modelo `m2` y las corridas de la herramienta del mismo dispositivo usan `m1`
- **THEN** `meta.json` incluye `"aviso_modelo": {"modelo_referencia": "m2", "modelos_herramienta": ["m1"]}`

### Requirement: Validador de la corrida
En la rama herramienta, `meta.json` DEBE (MUST) incluir `validador`, con el valor `completo` si la corrida se validó con el validador de schema y reglas (`req2model.validacion.validar`) o `solo_schema` si se validó con el doble que solo aplica el JSON Schema. La evaluación NO DEBE (MUST NOT) usar corridas con `"validador": "solo_schema"`.

#### Scenario: Corrida con el doble
- **WHEN** se lanza la rama herramienta y `req2model.validacion.validar` no existe
- **THEN** `meta.json` incluye `"validador": "solo_schema"`

#### Scenario: Corrida con el validador real
- **WHEN** se lanza la rama herramienta y `req2model.validacion.validar` existe
- **THEN** `meta.json` incluye `"validador": "completo"`

### Requirement: Corridas de la demo
Las corridas de la demostración DEBEN (MUST) guardarse en `demo/<corrida>/`, con la misma estructura que las de `salidas/`, y NO DEBEN (MUST NOT) usarse en la evaluación ni en el flujo que se ejecuta al levantar el sistema ni subirse al repositorio.

#### Scenario: Evaluación con demo
- **WHEN** `demo/` contiene corridas del enchufe
- **THEN** las corridas que usan la evaluación y el servicio `flujo` son solo las de `salidas/`
