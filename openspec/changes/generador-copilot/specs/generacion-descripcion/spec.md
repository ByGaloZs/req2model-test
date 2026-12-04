# Delta de especificación

## Purpose

Genera con IA, a través del Copilot SDK, la descripción estructurada de un dispositivo a partir de sus requisitos y su contexto, con un agente restringido y un bucle de corrección guiado por la validación.

## ADDED Requirements

### Requirement: Agente sin herramientas de serie
El agente DEBE (MUST) crearse con las herramientas de serie del Copilot SDK desactivadas (sin editar archivos ni ejecutar comandos) y con `submit_model` como única herramienta disponible.

#### Scenario: Configuración de la sesión
- **WHEN** se crea la sesión del agente para una corrida
- **THEN** la lista de herramientas disponibles contiene solo `submit_model`

### Requirement: Entrega mediante submit_model
El agente DEBE (MUST) entregar la descripción solo mediante `submit_model`, cuyo argumento es la descripción en JSON; el texto libre de la respuesta NO DEBE (MUST NOT) tomarse como descripción.

#### Scenario: Respuesta sin llamar a la herramienta
- **WHEN** el LLM responde con un JSON en texto sin llamar a `submit_model`
- **THEN** el intento cuenta como fallido y se le pide que use `submit_model`

### Requirement: Bucle de corrección con máximo de intentos
`submit_model` DEBE (MUST) validar la descripción con el validador inyectado y devolver al LLM la lista de errores en el formato del contrato; el bucle DEBE (MUST) terminar al recibir una descripción válida o al agotar el máximo de intentos (3 por defecto, configurable).

#### Scenario: Corrección en el segundo intento
- **WHEN** el primer envío tiene un error `tema_no_declarado` y el segundo es válido
- **THEN** la corrida termina con `"valida": true` e `"intentos": 2` en `meta.json`

#### Scenario: Intentos agotados
- **WHEN** los 3 envíos tienen errores
- **THEN** la corrida se guarda con `"valida": false`, la última descripción en `descripcion.json` y los errores de cada intento en `validacion.json`

### Requirement: Corrida guardada
Cada generación DEBE (MUST) guardar su corrida en `salidas/<corrida>/` según `salidas-guardadas`, incluidos todos los prompts y respuestas en orden, el modelo y la versión del LLM, la versión del SDK y la fecha.

#### Scenario: Prompts reproducibles
- **WHEN** termina una corrida de la rama herramienta
- **THEN** `prompts/` contiene el prompt de sistema, el de usuario con requisitos y contexto, y un archivo por cada corrección enviada

### Requirement: Orden de línea de comandos
La generación DEBE (MUST) poder lanzarse con `python -m req2model.generacion --dispositivo <id> --rama herramienta|referencia [--repeticiones N] [--modelo M] [--max-intentos K]`, leyendo `entradas/<id>/` y escribiendo una corrida por repetición.

#### Scenario: Sin credenciales de Copilot
- **WHEN** se lanza la orden sin sesión de Copilot disponible
- **THEN** termina con código distinto de 0 y un mensaje que dice que la generación necesita credenciales y que el pipeline puede usar las salidas guardadas, sin crear ninguna corrida
