# Delta de especificación

## ADDED Requirements

### Requirement: Pantalla Subir requisitos
La pantalla "Subir requisitos" DEBE (MUST) listar los dispositivos de `entradas/` y las corridas guardadas de cada uno, y permitir lanzar el flujo sobre una corrida guardada mostrando su progreso.

#### Scenario: Lanzar una corrida guardada
- **WHEN** la persona elige una corrida del enchufe y pulsa "Ejecutar"
- **THEN** la web muestra el progreso y, al terminar, enlaza a su resultado y su informe

### Requirement: Pantalla Resultado
La pantalla "Resultado" DEBE (MUST) mostrar de una corrida su modelo SysML v2, sus pruebas pytest y el estado de la validación (válida o no, número de intentos y errores de cada intento).

#### Scenario: Corrida que necesitó correcciones
- **WHEN** se abre el resultado de una corrida con `"intentos": 2`
- **THEN** se ven los errores del primer intento y que el segundo fue válido

### Requirement: Pantalla Informe
La pantalla "Informe" DEBE (MUST) mostrar una tabla con cada requisito, su veredicto (cumple, falla, sin prueba), enlaces a su elemento del modelo y a su prueba, y las métricas de cobertura de la corrida.

#### Scenario: Enlace a la prueba
- **WHEN** la persona pulsa el enlace de la prueba de REQ-001
- **THEN** la web muestra la función `test_VER_001` dentro de las pruebas de la corrida
