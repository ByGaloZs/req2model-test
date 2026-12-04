# Delta de especificación

## ADDED Requirements

### Requirement: Consulta de corridas
El backend DEBE (MUST) ofrecer `GET /api/corridas` (lista con `corrida`, `dispositivo`, `rama`, `fecha` y si tiene informe) y `GET /api/corridas/{corrida}` (metadatos, validación, modelo y pruebas).

#### Scenario: Corrida inexistente
- **WHEN** se pide `GET /api/corridas/no-existe`
- **THEN** el backend responde 404

### Requirement: Informe de una corrida
El backend DEBE (MUST) ofrecer `GET /api/corridas/{corrida}/informe` con el contenido de `informe.json`, y 404 si la corrida aún no se ha ejecutado.

#### Scenario: Corrida sin ejecutar
- **WHEN** se pide el informe de una corrida sin `informe.json`
- **THEN** el backend responde 404 con un mensaje que lo explica

### Requirement: Lanzar el flujo
El backend DEBE (MUST) ofrecer `POST /api/corridas/{corrida}/ejecutar`, que transforma, ejecuta contra la variante `correcto` e informa la corrida en segundo plano, sin credenciales de Copilot, y `GET /api/corridas/{corrida}/estado` para seguir su progreso.

#### Scenario: Ejecución sin credenciales
- **WHEN** se lanza la ejecución de una corrida guardada en un sistema sin credenciales de Copilot
- **THEN** termina con `informe.json` creado y el estado `terminado`
