# Delta de especificación

## MODIFIED Requirements

### Requirement: Resultados de ejecución
La ejecución de las pruebas de una corrida contra una variante del simulador DEBE (MUST) guardarse en `salidas/<corrida>/resultados/<variante>.json`, con `<variante>` igual a `correcto` o al identificador del error (`E01`…), como una lista de objetos con `prueba` (nombre de la función), `verifica` (`REQ-NNN` o `null` si no se puede determinar) y `resultado` (`pasa`, `falla` o `error`). Una prueba que verifica varios requisitos DEBE (MUST) guardarse como una entrada por requisito, sin repetirlos, todas con el mismo `prueba` y `resultado`.

#### Scenario: Prueba sin requisito trazado
- **WHEN** una prueba de la referencia no indica qué requisito verifica
- **THEN** su resultado se guarda con `"verifica": null`

#### Scenario: Prueba que verifica dos requisitos
- **WHEN** la prueba `test_cliente_anonimo_no_puede_conectarse` lleva `@pytest.mark.verifica("REQ-003")` y `@pytest.mark.verifica("REQ-020")` y pasa
- **THEN** se guardan dos entradas, una con `"verifica": "REQ-003"` y otra con `"verifica": "REQ-020"`, ambas con `"resultado": "pasa"`, y el informe cuenta la prueba para los dos requisitos
