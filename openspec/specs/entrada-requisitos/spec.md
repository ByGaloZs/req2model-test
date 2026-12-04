# entrada-requisitos Specification

## Purpose

Define el formato de la entrada de la herramienta: los requisitos de un dispositivo, cada uno con identificador y fuente, y el contexto MQTT del dispositivo que recibe la IA.

## Requirements

### Requirement: Archivo de requisitos
Los requisitos de un dispositivo DEBEN (MUST) guardarse en `entradas/<dispositivo>/requisitos.json` como una lista de objetos con `id` (`REQ-NNN`), `texto`, `tipo` (`funcional` o `seguridad`) y `fuente` (documento y sección o URL de la que procede).

#### Scenario: Requisito sin fuente
- **WHEN** un requisito de `requisitos.json` no tiene `fuente`
- **THEN** la prueba de formato de las entradas falla en CI

#### Scenario: Identificadores repetidos
- **WHEN** dos requisitos del archivo tienen el mismo `id`
- **THEN** la prueba de formato de las entradas falla en CI

### Requirement: Contexto del dispositivo
El contexto de un dispositivo DEBE (MUST) guardarse en `entradas/<dispositivo>/contexto.md` en texto libre con, como mínimo, los temas MQTT que usa, el formato de sus mensajes y su vocabulario; es dato de entrada y no código.

#### Scenario: Cambio de dispositivo
- **WHEN** se quiere usar la herramienta con otro dispositivo
- **THEN** basta con añadir `entradas/<otro>/requisitos.json` y `contexto.md`, sin cambiar código

### Requirement: Cerradura fuera del desarrollo
Durante el desarrollo NO DEBE (MUST NOT) existir en el repositorio `entradas/cerradura/` ni ningún ejemplo, prueba o simulador basado en la cerradura de Home Assistant.

#### Scenario: Revisión del repositorio
- **WHEN** se busca `cerradura` en `entradas/`, `ejemplos/` y `simuladores/` antes de la evaluación
- **THEN** no aparece ningún archivo
