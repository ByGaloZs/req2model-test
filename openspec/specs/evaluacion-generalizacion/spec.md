# evaluacion-generalizacion Specification

## Purpose

Calcula para la cerradura, un dispositivo no usado en el desarrollo, las mismas métricas que para el enchufe y las compara, para analizar si los resultados de la herramienta se mantienen con requisitos no vistos.

## Requirements

### Requirement: Mismas métricas sin ajustes
La evaluación de la cerradura DEBE (MUST) calcular las mismas métricas principales y de control que la del enchufe, con las dos ramas y el mismo modelo del LLM, sin cambiar el contrato, los prompts ni las plantillas.

#### Scenario: Comparación por métrica
- **WHEN** se generan los resultados de la cerradura
- **THEN** `docs/resultados.md` muestra, para cada métrica, el valor del enchufe y el de la cerradura en ambas ramas

### Requirement: Fuera de la decisión de la hipótesis
Los resultados de la cerradura NO DEBEN (MUST NOT) cambiar la decisión sobre la hipótesis, que se toma solo con el enchufe; si son peores, DEBEN (MUST) informarse como hallazgo.

#### Scenario: Caída en la cerradura
- **WHEN** la detección de errores de la herramienta en la cerradura es 20 puntos menor que en el enchufe
- **THEN** la decisión de la hipótesis no cambia y el informe recoge la caída como hallazgo de generalización
