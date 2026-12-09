# Delta de especificación

## ADDED Requirements

### Requirement: Restablecer el banco de pruebas
Al recibir `restablecer` en `sim/enchufe/control`, el simulador DEBE (MUST) volver al estado de arranque (relé apagado y `TelePeriod` de 10 segundos, contando el periodo desde ese momento) sin desconectarse ni publicar nada. Igual que `desconectar`, es una orden del banco de pruebas: solo la usa la ejecución entre una prueba y la siguiente.

#### Scenario: Restablecer después de cambiar el estado
- **WHEN** el relé está encendido y `TelePeriod` vale 30, y el usuario de pruebas publica `restablecer` en `sim/enchufe/control`
- **THEN** una consulta vacía en `cmnd/enchufe/POWER` responde `OFF`, una consulta vacía en `cmnd/enchufe/TelePeriod` responde `{"TelePeriod":10}` y el siguiente `tele/enchufe/STATE` llega a los 10 segundos
