# Delta de especificación

## ADDED Requirements

### Requirement: Flujo con el comando único
`docker compose up --build` DEBE (MUST), además de levantar los servicios, transformar, ejecutar contra la variante `correcto` e informar las corridas guardadas de la rama herramienta que no tengan `informe.json`, sin credenciales de Copilot.

#### Scenario: Clon nuevo
- **WHEN** se clona el repositorio y se ejecuta `docker compose up --build`
- **THEN** al terminar el servicio `flujo`, la web muestra el informe de al menos una corrida del enchufe
