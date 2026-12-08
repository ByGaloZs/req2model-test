# Delta de especificación

## ADDED Requirements

### Requirement: Estado inicial de cada prueba
Al ejecutar una corrida contra el simulador, la ejecución DEBE (MUST), antes de cada prueba, esperar a que el simulador esté conectado (`Online` en `tele/enchufe/LWT`), publicar `restablecer` en `sim/enchufe/control` y confirmar con una consulta vacía en `cmnd/enchufe/TelePeriod` (respuesta `{"TelePeriod":10}` en `stat/enchufe/RESULT`) que el simulador lo ha procesado. La confirmación NO DEBE (MUST NOT) usar una respuesta que cambie algún error inyectado del simulador. Si no lo consigue, la prueba DEBE (MUST) contar como `error`, no como `falla`. Lo mismo DEBE (MUST) valer para las pruebas de la herramienta y para las de la referencia.

#### Scenario: Una prueba cambia TelePeriod
- **WHEN** una prueba publica `30` en `cmnd/enchufe/TelePeriod` y la siguiente espera `tele/enchufe/STATE` 12 segundos
- **THEN** la siguiente empieza con `TelePeriod` de 10 segundos y pasa con el simulador correcto

#### Scenario: Después de una prueba de última voluntad
- **WHEN** una prueba publica `desconectar` y termina antes de que el simulador vuelva a conectarse
- **THEN** la siguiente prueba empieza cuando `tele/enchufe/LWT` vuelve a `Online`
