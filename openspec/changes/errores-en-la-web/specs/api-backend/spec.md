# Delta de especificación

## ADDED Requirements

### Requirement: Detección de errores de una corrida
El backend DEBE (MUST) ofrecer `GET /api/corridas/{corrida}/errores` con cada error inyectado del dispositivo de la corrida, el requisito que rompe y si la corrida lo detecta (`detectado`, `no_detectado` o `sin_ejecutar`), con las pruebas que lo detectan. Un error DEBE (MUST) contar como detectado solo si alguna prueba pasa contra `correcto` y falla o da error contra esa variante, igual que en la evaluación.

#### Scenario: Error detectado
- **WHEN** `test_VER_006` pasa en `resultados/correcto.json` y falla en `resultados/E03.json`
- **THEN** `E03` aparece como `detectado` con la prueba `test_VER_006`

#### Scenario: Prueba que ya fallaba
- **WHEN** la única prueba que falla en `resultados/E03.json` también fallaba en `resultados/correcto.json`
- **THEN** `E03` aparece como `no_detectado`

### Requirement: Ejecutar la demo con un error
El backend DEBE (MUST) aceptar `POST /api/corridas/{corrida}/ejecutar?variante=<error>` solo para corridas de la demo, solo con el error de la demo (`REQ2MODEL_DEMO_ERROR`) y solo si la corrida ya tiene `resultados/correcto.json`. Las pruebas DEBEN (MUST) ejecutarse contra el bróker del enchufe con error (`REQ2MODEL_DEMO_MQTT_HOST`) y dejar `resultados/<error>.json`.

#### Scenario: Corrida de salidas
- **WHEN** se pide ejecutar con error una corrida de `salidas/`
- **THEN** el backend responde 409 y no ejecuta nada

#### Scenario: Antes de probar con el enchufe correcto
- **WHEN** se pide ejecutar con error una corrida de la demo sin `resultados/correcto.json`
- **THEN** el backend responde 409 y explica que hay que ejecutarla antes con el enchufe correcto

### Requirement: Un simulador, una ejecución
Las ejecuciones lanzadas desde la API contra un mismo simulador DEBEN (MUST) hacerse de una en una. Mientras espera su turno, el estado de una corrida DEBE (MUST) estar `en_curso` con el paso `espera`.

#### Scenario: Dos corridas a la vez
- **WHEN** se lanzan dos corridas contra el enchufe correcto casi a la vez
- **THEN** la segunda espera con el paso `espera` hasta que termina la primera
