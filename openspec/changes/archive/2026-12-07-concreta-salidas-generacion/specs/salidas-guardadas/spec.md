# Delta de especificación

## ADDED Requirements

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
