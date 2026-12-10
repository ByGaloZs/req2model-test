# Delta de especificación

## ADDED Requirements

### Requirement: Token opcional para la demo
El servicio `backend` DEBE (MUST) recibir `COPILOT_GITHUB_TOKEN` del entorno en el que se levanta el sistema, si existe, y montar `demo/` con permiso de escritura. Ningún otro servicio DEBE (MUST) recibir el token, y el arranque NO DEBE (MUST NOT) depender de él.

#### Scenario: Arranque con token
- **WHEN** se levanta el sistema con `COPILOT_GITHUB_TOKEN` en el entorno
- **THEN** `GET /api/demo` indica que la generación está disponible

#### Scenario: Arranque sin token
- **WHEN** se levanta el sistema sin `COPILOT_GITHUB_TOKEN`
- **THEN** todos los servicios arrancan y la generación de la demo aparece como no disponible
