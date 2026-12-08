# generacion-descripcion Specification

## Purpose

Genera con IA, a través del Copilot SDK, la descripción estructurada de un dispositivo a partir de sus requisitos y su contexto, con un agente restringido y un bucle de corrección guiado por la validación.

## Requirements

### Requirement: Agente sin herramientas de serie
El agente DEBE (MUST) crearse con las herramientas de serie del Copilot SDK desactivadas (sin editar archivos ni ejecutar comandos) y con `submit_model` como única herramienta disponible.

#### Scenario: Configuración de la sesión
- **WHEN** se crea la sesión del agente para una corrida
- **THEN** la lista de herramientas disponibles contiene solo `submit_model`

#### Scenario: Comprobación sin llamar al LLM
- **WHEN** se ejecuta `python -m req2model.generacion.comprobar_sdk` con credenciales
- **THEN** imprime que la sesión de la herramienta ofrece solo `submit_model` y la de la referencia ninguna, sin enviar mensajes al LLM

### Requirement: Comprobación de la cuenta antes de generar
Al crear el cliente del Copilot SDK, la generación DEBE (MUST) pedir la lista de modelos de la cuenta, sin enviar mensajes al LLM, y DEBE (MUST) detenerse antes de crear ninguna corrida si el servicio rechaza el token, si la lista está vacía o si el modelo pedido no está en ella. El mensaje DEBE (MUST) explicar la causa sin volcar la traza ni las cabeceras de la petición.

#### Scenario: Modelo no disponible en la cuenta
- **WHEN** se lanza `python -m req2model.generacion` con un `--modelo` que no está en la lista de modelos de la cuenta
- **THEN** termina con código 2, sin crear ninguna corrida, y el mensaje remite a `python -m req2model.generacion.comprobar_sdk --modelos`

#### Scenario: Token rechazado por el servicio
- **WHEN** el estado de autenticación local es correcto pero el servicio rechaza el token al pedir la lista de modelos
- **THEN** la orden termina con código 2 y el mensaje dice que hace falta un token fine-grained con el permiso *Copilot Requests* en `COPILOT_GITHUB_TOKEN`

#### Scenario: Lista de modelos de la cuenta
- **WHEN** se ejecuta `python -m req2model.generacion.comprobar_sdk --modelos` con credenciales
- **THEN** imprime la cuenta y, por cada modelo, su identificador, si admite llamadas a herramientas, la política de la cuenta y el precio por millón de tokens de entrada y de salida, y marca como utilizables los que admiten herramientas, no están desactivados y no son `auto`, sin enviar mensajes al LLM

### Requirement: Entrega mediante submit_model
El agente DEBE (MUST) entregar la descripción solo mediante `submit_model`, cuyo argumento es la descripción en JSON; el texto libre de la respuesta NO DEBE (MUST NOT) tomarse como descripción.

#### Scenario: Respuesta sin llamar a la herramienta
- **WHEN** el LLM responde con un JSON en texto sin llamar a `submit_model`
- **THEN** el intento cuenta como fallido con el error `sin_submit_model` y el siguiente mensaje le pide que use `submit_model`

#### Scenario: Descripción enviada como cadena
- **WHEN** el argumento `descripcion` de `submit_model` es una cadena
- **THEN** se acepta si es JSON válido; si no, el intento tiene el error `json_invalido`

### Requirement: Bucle de corrección con máximo de intentos
`submit_model` DEBE (MUST) validar la descripción con el validador inyectado y devolver al LLM la lista de errores en el formato del contrato; el bucle DEBE (MUST) terminar al recibir una descripción válida o al agotar el máximo de intentos (3 por defecto, configurable). Cada turno con el LLM DEBE (MUST) contar como un intento; si quedan intentos, la corrección con los errores se envía como un mensaje nuevo.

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

### Requirement: Forma de los archivos de la generación
La corrida DEBE (MUST) guardar en `respuestas/NN-respuesta.md` el texto del turno cuyo prompt es `prompts/NN-*.md` y en `respuestas/NN-submit_model.json` los argumentos en bruto de su llamada a `submit_model`; `validacion.json` DEBE (MUST) tener un objeto `{"intento": n, "errores": [...]}` por intento, y `meta.json` DEBE (MUST) incluir `max_intentos`.

#### Scenario: Corrección tras un turno sin herramienta
- **WHEN** el primer turno responde solo con texto y el segundo llama a `submit_model` con una descripción válida
- **THEN** `respuestas/` contiene `02-respuesta.md`, `03-respuesta.md` y `03-submit_model.json`, y `validacion.json` tiene dos objetos, el primero con el error `sin_submit_model`

#### Scenario: Sin modelo ni pruebas en la rama herramienta
- **WHEN** termina una corrida de la rama herramienta
- **THEN** el generador no escribe `modelo.sysml` ni `pruebas/`, que los escribe la transformación

### Requirement: Errores propios de la generación
Los errores que produce la generación y no el validador (`sin_submit_model`, `sin_descripcion` y `json_invalido`) DEBEN (MUST) usar el formato del contrato (`ruta`, `codigo`, `mensaje`) con `ruta` vacía.

#### Scenario: Llamada sin descripción
- **WHEN** el LLM llama a `submit_model` sin el argumento `descripcion`
- **THEN** el intento tiene un error con `"codigo": "sin_descripcion"` y `"ruta": ""`

### Requirement: Orden de línea de comandos
La generación DEBE (MUST) poder lanzarse con `python -m req2model.generacion --dispositivo <id> --rama herramienta|referencia [--repeticiones N] [--modelo M] [--max-intentos K]`, leyendo `entradas/<id>/` y escribiendo una corrida por repetición.

#### Scenario: Sin credenciales de Copilot
- **WHEN** se lanza la orden sin sesión de Copilot disponible
- **THEN** termina con código distinto de 0 y un mensaje que dice que la generación necesita credenciales y que el pipeline puede usar las salidas guardadas, sin crear ninguna corrida

#### Scenario: Validador real disponible
- **WHEN** existe `req2model.validacion.validar`
- **THEN** la orden lo usa como validador; si no existe, usa el doble que solo aplica `schemas/descripcion.schema.json`
