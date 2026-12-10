# Delta de especificación

## ADDED Requirements

### Requirement: Corridas de la demo
Las corridas de la demostración DEBEN (MUST) guardarse en `demo/<corrida>/`, con la misma estructura que las de `salidas/`, y NO DEBEN (MUST NOT) usarse en la evaluación ni en el flujo que se ejecuta al levantar el sistema ni subirse al repositorio.

#### Scenario: Evaluación con demo
- **WHEN** `demo/` contiene corridas del enchufe
- **THEN** las corridas que usan la evaluación y el servicio `flujo` son solo las de `salidas/`
