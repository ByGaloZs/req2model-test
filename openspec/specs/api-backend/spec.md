# api-backend Specification

## Purpose

Expone la API HTTP del backend, que usarán la web y la línea de comandos para lanzar el flujo y consultar sus resultados, documentada automáticamente con OpenAPI.

## Requirements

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

### Requirement: Dispositivos de entrada
El backend DEBE (MUST) ofrecer `GET /api/dispositivos` con cada dispositivo de `entradas/` y su número de requisitos, para que la web pueda listarlos.

#### Scenario: Entradas del enchufe
- **WHEN** `entradas/enchufe/requisitos.json` tiene 4 requisitos
- **THEN** `GET /api/dispositivos` devuelve `[{"dispositivo": "enchufe", "requisitos": 4}]`

### Requirement: Consulta de corridas
El backend DEBE (MUST) ofrecer `GET /api/corridas` (lista con `corrida`, `dispositivo`, `rama`, `fecha` y si tiene informe) y `GET /api/corridas/{corrida}` (metadatos, requisitos de su entrada, validación, modelo y pruebas).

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

#### Scenario: Corrida ya en curso
- **WHEN** se lanza la ejecución de una corrida que ya se está ejecutando
- **THEN** el backend responde 409 y no la lanza otra vez
