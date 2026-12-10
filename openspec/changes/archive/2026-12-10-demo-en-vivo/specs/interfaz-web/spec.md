# Delta de especificación

## ADDED Requirements

### Requirement: Demo en Subir requisitos
La pantalla "Subir requisitos" DEBE (MUST) mostrar al principio un bloque "Demo" con las corridas de `demo/`, un botón "Generar" para la herramienta y otro para la IA directa (desactivados, con el motivo, si la generación no está disponible), el tiempo de la generación en curso y un botón "Reiniciar demo". Las corridas de la demo DEBEN (MUST) poder ejecutarse y verse en "Resultado", "Prompts" e "Informe" como las demás.

#### Scenario: Generar con la herramienta
- **WHEN** la generación está disponible y se pulsa "Generar" de la herramienta
- **THEN** se ve que está generando y, al terminar, la corrida nueva aparece en el bloque "Demo" como "Sin ejecutar"

#### Scenario: Sin token
- **WHEN** la generación no está disponible
- **THEN** los botones "Generar" están desactivados y se explica cómo activarla, y las corridas que ya hay en la demo se pueden ejecutar
