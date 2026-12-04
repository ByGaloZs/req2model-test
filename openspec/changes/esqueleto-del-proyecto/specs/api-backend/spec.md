# Delta de especificación

## Purpose

Expone la API HTTP del backend, que usarán la web y la línea de comandos para lanzar el flujo y consultar sus resultados, documentada automáticamente con OpenAPI.

## ADDED Requirements

### Requirement: Comprobación de salud
El backend DEBE (MUST) responder en `GET /api/salud` con código 200 y un JSON que incluye `estado` con el valor `"ok"` y la `version` del backend.

#### Scenario: Backend en marcha
- **WHEN** un cliente hace `GET /api/salud`
- **THEN** recibe código 200 y un JSON con `"estado": "ok"` y el campo `version`

### Requirement: Documentación OpenAPI
El backend DEBE (MUST) publicar la descripción OpenAPI de su API en `GET /api/openapi.json` y una página de documentación interactiva en `/api/docs`.

#### Scenario: Consulta del contrato
- **WHEN** un cliente hace `GET /api/openapi.json`
- **THEN** recibe un documento OpenAPI válido que incluye la ruta `/api/salud`

### Requirement: Prefijo común de la API
Todas las rutas de la API DEBEN (MUST) colgar del prefijo `/api`, para que la web pueda reenviarlas al backend con una sola regla.

#### Scenario: Ruta fuera del prefijo
- **WHEN** un cliente hace `GET /salud` (sin el prefijo `/api`)
- **THEN** recibe código 404

### Requirement: Arranque sin credenciales externas
El backend DEBE (MUST) arrancar y responder a la comprobación de salud sin credenciales de Copilot ni de ningún servicio externo.

#### Scenario: Arranque sin variables de GitHub
- **WHEN** el backend arranca sin ninguna variable de entorno de GitHub ni de Copilot
- **THEN** `GET /api/salud` responde con código 200
