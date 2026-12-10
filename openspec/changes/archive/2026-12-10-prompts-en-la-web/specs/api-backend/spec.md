# Delta de especificación

## ADDED Requirements

### Requirement: Prompts de una corrida
El backend DEBE (MUST) ofrecer `GET /api/corridas/{corrida}/prompts` con los mensajes enviados al LLM (`prompts/NN-<tipo>.md`), en orden, cada uno con su número, su tipo (`sistema`, `usuario`, `correccion`), su contenido y las respuestas del LLM con el mismo número (`respuestas/NN-*`). Las respuestas vacías NO DEBEN (MUST NOT) incluirse.

#### Scenario: Corrida con una corrección
- **WHEN** se piden los prompts de una corrida con `01-sistema.md`, `02-usuario.md` y `03-correccion.md`
- **THEN** el backend devuelve los tres mensajes en ese orden, y el 3 con las respuestas `03-respuesta.md` y `03-submit_model.json`

#### Scenario: Corrida inexistente
- **WHEN** se piden los prompts de una corrida que no existe
- **THEN** el backend responde 404
