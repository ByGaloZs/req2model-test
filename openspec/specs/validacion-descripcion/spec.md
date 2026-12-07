# validacion-descripcion Specification

## Purpose

Valida de forma determinista, sin IA, la descripción estructurada contra el schema y las reglas de coherencia del contrato, y devuelve los errores en un formato que el generador puede reenviar a la IA.

## Requirements

### Requirement: Validación completa
La validación DEBE (MUST) aplicar primero el JSON Schema y, si este no falla, todas las reglas de coherencia de `descripcion-estructurada`, y devolver todos los errores encontrados, no solo el primero.

#### Scenario: Dos errores de reglas
- **WHEN** una descripción tiene un tema no declarado y un requisito sin verificación ni marca
- **THEN** la lista contiene un error `tema_no_declarado` y otro `requisito_sin_verificacion`

#### Scenario: Error del schema
- **WHEN** la descripción no cumple el schema
- **THEN** se devuelven los errores con `codigo` `schema` y no se evalúan las reglas

### Requirement: Determinismo
La validación DEBE (MUST) devolver la misma lista de errores, en el mismo orden, para la misma entrada.

#### Scenario: Dos ejecuciones
- **WHEN** se valida dos veces la misma descripción inválida
- **THEN** ambas listas de errores son idénticas

### Requirement: Orden de línea de comandos
`python -m req2model.validacion <ruta>` DEBE (MUST) imprimir la lista de errores en JSON y terminar con código 0 si es válida y 1 si no lo es.

#### Scenario: Ejemplo del contrato
- **WHEN** se ejecuta con `ejemplos/enchufe.descripcion.json`
- **THEN** imprime `[]` y termina con código 0
