# requisitos-enchufe Specification

## Purpose

Define el conjunto de requisitos del enchufe inteligente con el que se desarrolla y se evalúa la herramienta, derivado de la documentación MQTT de Tasmota y de ETSI EN 303 645, con la fuente de cada uno.

## Requirements

### Requirement: Conjunto de requisitos
`entradas/enchufe/requisitos.json` DEBE (MUST) contener entre 18 y 22 requisitos en el formato de `entrada-requisitos`, incluidos los 4 del ejemplo del contrato, con al menos 3 de tipo `seguridad`.

#### Scenario: Recuento
- **WHEN** se cargan los requisitos del enchufe
- **THEN** hay entre 18 y 22, sin ids repetidos, y al menos 3 son de tipo `seguridad`

### Requirement: Fuente de cada requisito
Cada requisito DEBE (MUST) citar en `fuente` la página y la sección de la documentación de Tasmota o la cláusula de ETSI EN 303 645 de la que procede, y NO DEBE (MUST NOT) copiar texto de ETSI más allá de una cita breve.

#### Scenario: Requisito de seguridad
- **WHEN** se revisa un requisito de tipo `seguridad`
- **THEN** su `fuente` indica la cláusula de ETSI EN 303 645 V2.1.1

### Requirement: Requisitos observables y no observables
El conjunto DEBE (MUST) incluir algún requisito que no se pueda comprobar con el vocabulario de pasos, para medir la expresabilidad, y no DEBE (MUST NOT) escribirse pensando en las pruebas que se van a generar.

#### Scenario: Requisito no observable
- **WHEN** la herramienta procesa el conjunto
- **THEN** al menos un requisito acaba marcado `sin_prueba`
