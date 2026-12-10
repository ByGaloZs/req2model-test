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

### Requirement: Prompts de una corrida
El backend DEBE (MUST) ofrecer `GET /api/corridas/{corrida}/prompts` con los mensajes enviados al LLM (`prompts/NN-<tipo>.md`), en orden, cada uno con su número, su tipo (`sistema`, `usuario`, `correccion`), su contenido y las respuestas del LLM con el mismo número (`respuestas/NN-*`). Las respuestas vacías NO DEBEN (MUST NOT) incluirse.

#### Scenario: Corrida con una corrección
- **WHEN** se piden los prompts de una corrida con `01-sistema.md`, `02-usuario.md` y `03-correccion.md`
- **THEN** el backend devuelve los tres mensajes en ese orden, y el 3 con las respuestas `03-respuesta.md` y `03-submit_model.json`

#### Scenario: Corrida inexistente
- **WHEN** se piden los prompts de una corrida que no existe
- **THEN** el backend responde 404

### Requirement: Detección de errores de una corrida
El backend DEBE (MUST) ofrecer `GET /api/corridas/{corrida}/errores` con cada error inyectado del dispositivo de la corrida, el requisito que rompe y si la corrida lo detecta (`detectado`, `no_detectado` o `sin_ejecutar`), con las pruebas que lo detectan. Un error DEBE (MUST) contar como detectado solo si alguna prueba pasa contra `correcto` y falla o da error contra esa variante, igual que en la evaluación.

#### Scenario: Error detectado
- **WHEN** `test_VER_006` pasa en `resultados/correcto.json` y falla en `resultados/E03.json`
- **THEN** `E03` aparece como `detectado` con la prueba `test_VER_006`

#### Scenario: Prueba que ya fallaba
- **WHEN** la única prueba que falla en `resultados/E03.json` también fallaba en `resultados/correcto.json`
- **THEN** `E03` aparece como `no_detectado`

### Requirement: Ejecutar la demo con un error
El backend DEBE (MUST) aceptar `POST /api/corridas/{corrida}/ejecutar?variante=<error>` solo para corridas de la demo, solo con el error de la demo (`REQ2MODEL_DEMO_ERROR`) y solo si la corrida ya tiene `resultados/correcto.json`. Las pruebas DEBEN (MUST) ejecutarse contra el bróker del enchufe con error (`REQ2MODEL_DEMO_MQTT_HOST`) y dejar `resultados/<error>.json`.

#### Scenario: Corrida de salidas
- **WHEN** se pide ejecutar con error una corrida de `salidas/`
- **THEN** el backend responde 409 y no ejecuta nada

#### Scenario: Antes de probar con el enchufe correcto
- **WHEN** se pide ejecutar con error una corrida de la demo sin `resultados/correcto.json`
- **THEN** el backend responde 409 y explica que hay que ejecutarla antes con el enchufe correcto

### Requirement: Un simulador, una ejecución
Las ejecuciones lanzadas desde la API contra un mismo simulador DEBEN (MUST) hacerse de una en una. Mientras espera su turno, el estado de una corrida DEBE (MUST) estar `en_curso` con el paso `espera`.

#### Scenario: Dos corridas a la vez
- **WHEN** se lanzan dos corridas contra el enchufe correcto casi a la vez
- **THEN** la segunda espera con el paso `espera` hasta que termina la primera
