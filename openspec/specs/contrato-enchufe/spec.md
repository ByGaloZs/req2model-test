# contrato-enchufe Specification

## Purpose

Define la interfaz MQTT del enchufe simulado, basada en la documentación MQTT de Tasmota: temas, cargas útiles, usuarios y ACL del bróker y el tema de control del banco de pruebas, para que el simulador y las pruebas generadas se puedan construir por separado.

## Requirements

### Requirement: Temas del enchufe
El enchufe simulado DEBE (MUST) usar el tema de dispositivo `enchufe` con los prefijos de Tasmota: se suscribe a `cmnd/enchufe/POWER` y `cmnd/enchufe/TelePeriod`, y publica en `stat/enchufe/POWER`, `stat/enchufe/RESULT`, `tele/enchufe/STATE` y `tele/enchufe/LWT`.

#### Scenario: Orden de encendido
- **WHEN** el usuario de pruebas publica `ON` en `cmnd/enchufe/POWER`
- **THEN** el enchufe publica `{"POWER":"ON"}` en `stat/enchufe/RESULT` y `ON` en `stat/enchufe/POWER`

#### Scenario: Consulta de estado
- **WHEN** el usuario de pruebas publica una carga vacía en `cmnd/enchufe/POWER`
- **THEN** el enchufe publica su estado actual (`ON` u `OFF`) en `stat/enchufe/POWER` sin cambiarlo

### Requirement: Órdenes de potencia
El enchufe DEBE (MUST) aceptar en `cmnd/enchufe/POWER` las cargas `ON`, `OFF`, `TOGGLE`, `1`, `0` y `2` (sin distinguir mayúsculas), y DEBE (MUST) ignorar cualquier otra sin cambiar de estado.

#### Scenario: Orden desconocida
- **WHEN** se publica `ENCIENDE` en `cmnd/enchufe/POWER`
- **THEN** el estado no cambia y no se publica nada en `stat/enchufe/POWER`

### Requirement: Telemetría periódica
El enchufe DEBE (MUST) publicar cada `TelePeriod` segundos en `tele/enchufe/STATE` un JSON con al menos `Time` (ISO 8601), `Uptime`, `UptimeSec` y `POWER`; `TelePeriod` vale 10 por defecto en el simulador y se cambia publicando un entero entre 10 y 3600 en `cmnd/enchufe/TelePeriod`, que se confirma con `{"TelePeriod":N}` en `stat/enchufe/RESULT`.

#### Scenario: Cambio de periodo
- **WHEN** se publica `30` en `cmnd/enchufe/TelePeriod`
- **THEN** el enchufe responde `{"TelePeriod":30}` en `stat/enchufe/RESULT` y desde ese momento publica `tele/enchufe/STATE` cada 30 segundos

### Requirement: Última voluntad
El enchufe DEBE (MUST) conectarse con un mensaje de última voluntad `Offline`, retenido, en `tele/enchufe/LWT`, y publicar `Online`, retenido, en ese tema al conectarse.

#### Scenario: Desconexión abrupta
- **WHEN** el enchufe pierde la conexión sin enviar DISCONNECT
- **THEN** el bróker publica `Offline` en `tele/enchufe/LWT`

### Requirement: Control del banco de pruebas
El simulador DEBE (MUST) suscribirse a `sim/enchufe/control` y, al recibir `desconectar`, cerrar la conexión TCP sin DISCONNECT y volver a conectarse a los 2 segundos; este tema es del banco de pruebas, no del dispositivo, y solo lo usan los pasos `last_will`.

#### Scenario: Prueba de última voluntad
- **WHEN** el usuario de pruebas publica `desconectar` en `sim/enchufe/control`
- **THEN** llega `Offline` a `tele/enchufe/LWT` y, a los pocos segundos, `Online`

### Requirement: Usuarios y ACL del bróker
El bróker DEBE (MUST) tener, además del usuario `req2model`, el usuario `enchufe` (escribe en `stat/enchufe/#` y `tele/enchufe/#`, lee `cmnd/enchufe/#` y `sim/enchufe/control`) y el usuario `pruebas` (escribe en `cmnd/enchufe/#` y `sim/enchufe/control`, lee `stat/enchufe/#` y `tele/enchufe/#`); sus contraseñas se configuran con `MQTT_ENCHUFE_CONTRASENA` y `MQTT_PRUEBAS_CONTRASENA`, con valores de prueba por defecto.

#### Scenario: Suplantación del dispositivo
- **WHEN** el usuario `pruebas` publica en `stat/enchufe/POWER`
- **THEN** el bróker deniega la publicación

### Requirement: Conexión de las pruebas generadas
Las pruebas generadas DEBEN (MUST) conectarse con el usuario `pruebas` leyendo `MQTT_HOST` (por defecto `localhost`), `MQTT_PUERTO` (por defecto `1883`) y `MQTT_PRUEBAS_CONTRASENA` del entorno.

#### Scenario: Ejecución dentro de Docker Compose
- **WHEN** las pruebas se ejecutan en un contenedor con `MQTT_HOST=broker`
- **THEN** se conectan al bróker del Compose sin cambiar el código generado

### Requirement: Errores inyectados seleccionables
El simulador DEBE (MUST) arrancar con el comportamiento correcto y DEBE (MUST) permitir activar errores inyectados mediante `ENCHUFE_ERRORES`, una lista separada por comas de identificadores `E01` a `E10`.

#### Scenario: Simulador con un error
- **WHEN** el simulador arranca con `ENCHUFE_ERRORES=E02`
- **THEN** se comporta como el correcto salvo en el fallo descrito para `E02`

### Requirement: Restablecer el banco de pruebas
Al recibir `restablecer` en `sim/enchufe/control`, el simulador DEBE (MUST) volver al estado de arranque (relé apagado y `TelePeriod` de 10 segundos, contando el periodo desde ese momento) sin desconectarse ni publicar nada. Igual que `desconectar`, es una orden del banco de pruebas: solo la usa la ejecución entre una prueba y la siguiente.

#### Scenario: Restablecer después de cambiar el estado
- **WHEN** el relé está encendido y `TelePeriod` vale 30, y el usuario de pruebas publica `restablecer` en `sim/enchufe/control`
- **THEN** una consulta vacía en `cmnd/enchufe/POWER` responde `OFF`, una consulta vacía en `cmnd/enchufe/TelePeriod` responde `{"TelePeriod":10}` y el siguiente `tele/enchufe/STATE` llega a los 10 segundos
