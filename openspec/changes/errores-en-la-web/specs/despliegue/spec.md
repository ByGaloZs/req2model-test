# Delta de especificación

## ADDED Requirements

### Requirement: Enchufe con error para la demo
El sistema DEBE (MUST) levantar, además del enchufe correcto, un enchufe con el error de la demo (`DEMO_ERROR`, por defecto `E03`) en su propio bróker, para que las pruebas con error no alteren al enchufe correcto. El backend DEBE (MUST) recibir ese error y la dirección de ese bróker, y leer `simuladores/` en solo lectura.

#### Scenario: Arranque por defecto
- **WHEN** se levanta el sistema sin `DEMO_ERROR`
- **THEN** el enchufe con error arranca con `E03` y `GET /api/demo` lo indica
