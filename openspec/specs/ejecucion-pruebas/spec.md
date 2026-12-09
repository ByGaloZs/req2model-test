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
