# Delta de especificación

## ADDED Requirements

### Requirement: Corridas de la demo
El backend DEBE (MUST) ofrecer `GET /api/demo` con las corridas de `demo/` (cada una con `corrida` igual a `demo-<nombre>`, `dispositivo`, `rama`, `fecha` y si tiene informe) y si la generación está disponible. Las rutas `/api/corridas/{corrida}…` DEBEN (MUST) aceptar esos identificadores para consultar, ejecutar e informar una corrida de la demo, y `GET /api/corridas` NO DEBE (MUST NOT) incluirlas.

#### Scenario: Corrida de la demo sin ejecutar
- **WHEN** `demo/` tiene una corrida de la herramienta sin `informe.json`
- **THEN** `GET /api/demo` la devuelve con `tiene_informe` falso, y `GET /api/corridas` no la incluye

#### Scenario: Ejecutar una corrida de la demo
- **WHEN** se lanza `POST /api/corridas/demo-<nombre>/ejecutar`
- **THEN** el flujo escribe `informe.json` en `demo/<nombre>/` y no toca `salidas/`

### Requirement: Generar en la demo
El backend DEBE (MUST) ofrecer `POST /api/demo/generar` con `dispositivo` y `rama`, que genera una corrida con el LLM en segundo plano y la guarda en `demo/`, y `GET /api/demo/generar/{dispositivo}/{rama}` para seguir su estado. La generación solo DEBE (MUST) estar disponible si el backend tiene un token de Copilot.

#### Scenario: Sin token
- **WHEN** el backend no tiene `COPILOT_GITHUB_TOKEN`, `GH_TOKEN` ni `GITHUB_TOKEN`
- **THEN** `GET /api/demo` indica que la generación no está disponible y `POST /api/demo/generar` responde 503

#### Scenario: Generación terminada
- **WHEN** termina una generación lanzada desde la API
- **THEN** su estado es `terminado` con el identificador `demo-<nombre>` de la corrida nueva, que está en `demo/` y no en `salidas/`

#### Scenario: Generación ya en curso
- **WHEN** se pide generar para un dispositivo y una rama que ya se están generando
- **THEN** el backend responde 409 y no lanza otra

### Requirement: Reiniciar la demo
El backend DEBE (MUST) ofrecer `POST /api/demo/reiniciar`, que borra las corridas de `demo/`, sin tocar nada fuera de esa carpeta.

#### Scenario: Demo después de ensayar
- **WHEN** se reinicia la demo después de generar y ejecutar corridas
- **THEN** `GET /api/demo` no devuelve ninguna corrida y `salidas/` no ha cambiado
