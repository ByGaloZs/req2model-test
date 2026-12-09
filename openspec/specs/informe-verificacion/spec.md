# informe-verificacion Specification

## Purpose

Calcula, sin IA, el veredicto de cada requisito de una corrida a partir de los resultados de ejecución, con su trazabilidad al modelo y a las pruebas, y la cobertura de la corrida.

## Requirements

### Requirement: Veredicto por requisito
El informe DEBE (MUST) asignar a cada requisito de la entrada `cumple` si tiene al menos una prueba y todas pasan contra la variante `correcto`, `falla` si alguna falla o da error, y `sin_prueba` si no tiene ninguna prueba trazada.

#### Scenario: Una prueba pasa y otra falla
- **WHEN** REQ-002 tiene dos pruebas y una falla
- **THEN** su veredicto es `falla`

#### Scenario: Requisito sin prueba trazada
- **WHEN** ninguna prueba de la corrida lleva `verifica("REQ-010")`
- **THEN** el veredicto de REQ-010 es `sin_prueba`

### Requirement: Cobertura de la corrida
El informe DEBE (MUST) incluir el número de requisitos y los porcentajes de requisitos con al menos una prueba trazada, que cumplen, que fallan y sin prueba.

#### Scenario: Corrida de ejemplo
- **WHEN** se genera el informe de una corrida con 4 requisitos, 2 que cumplen, 1 que falla y 1 sin prueba
- **THEN** la cobertura estructural es 75 % y los porcentajes suman 100 %
