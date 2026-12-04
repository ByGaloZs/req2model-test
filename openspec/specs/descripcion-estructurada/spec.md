# descripcion-estructurada Specification

## Purpose

Define la descripción estructurada en JSON que produce la etapa de generación y que consumen la validación y la transformación: su forma, el vocabulario cerrado de pasos de prueba, las reglas de coherencia y el formato de los errores de validación.

## Requirements

### Requirement: Schema publicado
El repositorio DEBE (MUST) contener `schemas/descripcion.schema.json`, un JSON Schema draft 2020-12 con `version` igual a `"1.0"` y los apartados `dispositivo`, `partes`, `temas`, `mensajes`, `estados`, `requisitos` y `verificaciones`, sin admitir propiedades no declaradas.

#### Scenario: Propiedad desconocida
- **WHEN** una descripción incluye una propiedad que el schema no declara
- **THEN** la validación contra el schema la rechaza

### Requirement: Vocabulario cerrado de pasos
Cada paso de una verificación DEBE (MUST) ser de uno de estos tipos: `estado_previo`, `publicar`, `esperar_mensaje`, `no_llega_mensaje`, `comparar_contenido`, `periodicidad`, `last_will`, `conectar_sin_credenciales` o `publicar_no_permitido`, con los campos obligatorios de su tipo.

#### Scenario: Tipo de paso inventado
- **WHEN** una verificación contiene un paso con `"tipo": "ejecutar_script"`
- **THEN** la validación contra el schema la rechaza

#### Scenario: Espera sin plazo
- **WHEN** un paso `esperar_mensaje` no tiene `plazo_ms`
- **THEN** la validación contra el schema la rechaza

### Requirement: Marca sin prueba
Un requisito que no se puede expresar con el vocabulario de pasos DEBE (MUST) llevar `sin_prueba` con un `motivo`, y en ese caso NO DEBE (MUST NOT) tener verificaciones; un requisito sin esa marca DEBE (MUST) tener al menos una verificación.

#### Scenario: Requisito sin verificación ni marca
- **WHEN** un requisito no tiene `sin_prueba` y ninguna verificación lo referencia
- **THEN** la validación devuelve un error `requisito_sin_verificacion` en la ruta de ese requisito

#### Scenario: Requisito marcado con verificación
- **WHEN** un requisito tiene `sin_prueba` y una verificación lo referencia
- **THEN** la validación devuelve un error `sin_prueba_con_verificacion`

### Requirement: Reglas de coherencia
Además del schema, la validación DEBE (MUST) comprobar: identificadores únicos en cada apartado; que `verifica` y `parte` referencian elementos existentes; que cada tema usado en un paso o mensaje está declarado en `temas`; que `estado_previo` referencia un estado declarado y solo aparece como primer paso; y que cada `comparar_contenido` va precedido por un `esperar_mensaje` del mismo tema en la misma verificación.

#### Scenario: Tema no declarado
- **WHEN** un paso publica en `cmnd/enchufe/Power2` y ese tema no está en `temas`
- **THEN** la validación devuelve un error `tema_no_declarado` con la ruta del paso

#### Scenario: Comparación sin mensaje previo
- **WHEN** un `comparar_contenido` sobre `tele/enchufe/STATE` no tiene antes un `esperar_mensaje` de ese tema
- **THEN** la validación devuelve un error `comparacion_sin_mensaje`

### Requirement: Formato de los errores de validación
La validación DEBE (MUST) devolver una lista de errores en la que cada error es un objeto con `ruta` (JSON Pointer al elemento), `codigo` (identificador estable en minúsculas) y `mensaje` (texto en español para la IA); una descripción válida produce la lista vacía.

#### Scenario: Descripción válida
- **WHEN** se valida `ejemplos/enchufe.descripcion.json`
- **THEN** la lista de errores está vacía

#### Scenario: Error del schema
- **WHEN** a un paso le falta un campo obligatorio
- **THEN** la lista contiene un error con `codigo` `schema`, la `ruta` del paso y un `mensaje` que nombra el campo

### Requirement: Ejemplo de referencia
El repositorio DEBE (MUST) contener `ejemplos/enchufe.descripcion.json`, hecho a mano a partir de la documentación de Tasmota y de ETSI EN 303 645, con entre 3 y 5 requisitos, al menos uno marcado `sin_prueba`, y válido contra el schema y las reglas; el CI DEBE (MUST) comprobarlo.

#### Scenario: El ejemplo deja de validar
- **WHEN** un cambio del schema hace que el ejemplo no valide
- **THEN** el CI falla
