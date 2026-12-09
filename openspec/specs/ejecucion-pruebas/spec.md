# ejecucion-pruebas Specification

## Purpose

Ejecuta sin IA las pruebas pytest de una corrida contra una variante del dispositivo simulado y registra el resultado de cada prueba con el requisito que verifica.

## Requirements

### Requirement: Ejecución de una corrida
`python -m req2model.ejecucion <corrida> --variante <v>` DEBE (MUST) ejecutar con pytest `salidas/<corrida>/pruebas/` contra el bróker y el simulador configurados en el entorno y escribir `resultados/<v>.json` según `salidas-guardadas`.

#### Scenario: Prueba que falla
- **WHEN** una prueba de la corrida falla contra el simulador
- **THEN** su entrada en `resultados/correcto.json` tiene `"resultado": "falla"`

#### Scenario: Pruebas que no se pueden cargar
- **WHEN** el archivo de pruebas tiene un error de sintaxis (por ejemplo, en la referencia)
- **THEN** se registra un único resultado `error` con `"verifica": null` y la orden no se interrumpe

### Requirement: Trazabilidad desde el marcador
La ejecución DEBE (MUST) obtener el requisito de cada prueba del marcador `@pytest.mark.verifica`, y usar `null` cuando la prueba no lo tenga.

#### Scenario: Prueba con marcador
- **WHEN** se ejecuta `test_VER_001` marcada con `verifica("REQ-001")`
- **THEN** su resultado tiene `"verifica": "REQ-001"`

### Requirement: Variantes del simulador
La ejecución DEBE (MUST) poder repetirse contra cada variante del simulador (`correcto` o un error `E0N`) sin regenerar las pruebas; la ejecución no arranca ni reinicia el simulador, solo etiqueta el resultado con la variante indicada.

#### Scenario: Variante con error
- **WHEN** el simulador está arrancado con `ENCHUFE_ERRORES=E02` y se ejecuta con `--variante E02`
- **THEN** el resultado se guarda en `resultados/E02.json` sin tocar `resultados/correcto.json`

### Requirement: Estado inicial de cada prueba
Al ejecutar una corrida contra el simulador, la ejecución DEBE (MUST), antes de cada prueba, restablecer el simulador del dispositivo de la corrida (`dispositivo` de su `meta.json`; el enchufe si no lo indica) y confirmar que lo ha procesado:

- **Enchufe:** esperar `Online` en `tele/enchufe/LWT`, publicar `restablecer` en `sim/enchufe/control` y confirmar con una consulta vacía en `cmnd/enchufe/TelePeriod` (respuesta `{"TelePeriod":10}` en `stat/enchufe/RESULT`).
- **Cerradura:** esperar `online` en `cerradura/availability`, publicar dos veces `restablecer` en `sim/cerradura/control` y confirmar con dos `LOCKED` en `cerradura/state`. Así un estado final de una orden anterior que llegue justo antes no confirma el restablecimiento.

La confirmación NO DEBE (MUST NOT) usar una respuesta que cambie algún error inyectado del simulador. Si no lo consigue, o el dispositivo no tiene banco de pruebas, la prueba DEBE (MUST) contar como `error`, no como `falla`. Lo mismo DEBE (MUST) valer para las pruebas de la herramienta y para las de la referencia.

#### Scenario: Una prueba cambia TelePeriod
- **WHEN** una prueba publica `30` en `cmnd/enchufe/TelePeriod` y la siguiente espera `tele/enchufe/STATE` 12 segundos
- **THEN** la siguiente empieza con `TelePeriod` de 10 segundos y pasa con el simulador correcto

#### Scenario: Después de una prueba de última voluntad
- **WHEN** una prueba publica `desconectar` y termina antes de que el simulador vuelva a conectarse
- **THEN** la siguiente prueba empieza cuando `tele/enchufe/LWT` vuelve a `Online`

#### Scenario: Corrida de la cerradura
- **WHEN** se ejecuta una corrida con `"dispositivo": "cerradura"` y una prueba deja la cerradura desbloqueada
- **THEN** la siguiente prueba empieza con la cerradura bloqueada, después de recibir dos `LOCKED` en `cerradura/state`

#### Scenario: Dispositivo sin banco de pruebas
- **WHEN** se ejecuta con restablecimiento una corrida de un dispositivo que la ejecución no sabe restablecer
- **THEN** cada prueba cuenta como `error`
