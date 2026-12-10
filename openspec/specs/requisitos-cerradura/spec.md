# requisitos-cerradura Specification

## Purpose

Define el conjunto de requisitos de la cerradura inteligente con el que se analiza la generalización de la herramienta, derivado de la documentación MQTT Lock de Home Assistant y de ETSI EN 303 645, con la fuente de cada uno.

## Requirements

### Requirement: Conjunto de requisitos de la cerradura
`entradas/cerradura/requisitos.json` DEBE (MUST) contener entre 8 y 12 requisitos en el formato de `entrada-requisitos`, con al menos 2 de tipo `seguridad`, cada uno con su `fuente`.

#### Scenario: Recuento
- **WHEN** se cargan los requisitos de la cerradura
- **THEN** hay entre 8 y 12, sin ids repetidos, al menos 2 de tipo `seguridad` y todos con `fuente`

### Requirement: Escritos después del desarrollo
Los requisitos de la cerradura NO DEBEN (MUST NOT) añadirse al repositorio antes de que estén archivados los cambios del generador, el validador y la transformación, y el simulador del enchufe.

#### Scenario: Orden de los commits
- **WHEN** se revisa el historial de `main`
- **THEN** el primer commit que crea `entradas/cerradura/` es posterior al archivado de esos cambios
