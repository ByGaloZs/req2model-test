# Delta de especificación

## ADDED Requirements

### Requirement: Errores inyectados en el informe
La pantalla "Informe" DEBE (MUST) mostrar, para la corrida elegida, cada error inyectado, el requisito que rompe, si la corrida lo detecta y con qué pruebas, y cuántos detecta de los ejecutados.

#### Scenario: Corrida evaluada
- **WHEN** se abre el informe de una corrida con `resultados/E01.json` … `E10.json`
- **THEN** se ve cada error como "Detectado" o "No detectado" y el total de detectados

### Requirement: Probar la demo con el enchufe con error
El bloque "Demo" DEBE (MUST) indicar qué error tiene el enchufe de la demo y ofrecer en cada corrida "Ejecutar con <error>", activo solo cuando ya se ha ejecutado contra el enchufe correcto. Al terminar, la fila DEBE (MUST) indicar si la corrida detectó el error.

#### Scenario: Herramienta y referencia contra E03
- **WHEN** se ejecutan con E03 una corrida de la herramienta y otra de la IA directa
- **THEN** cada fila indica si detectó E03, y su informe lo muestra en "Errores inyectados"
