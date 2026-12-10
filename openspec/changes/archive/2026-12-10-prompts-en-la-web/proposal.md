# Propuesta: prompts de la IA en la web

**Responsable:** A, Mario Padilla. **Revisa:** D (Matteo Davidhi, API y web).

## Por qué

Cada corrida guarda lo que se envió al LLM (`prompts/`) y lo que respondió (`respuestas/`), pero la web no lo muestra. Para la presentación, y para comparar las dos ramas, hace falta ver qué recibió la IA: el prompt de sistema, los requisitos y el contexto, y los mensajes de corrección con los errores de validación. Hoy hay que abrir los archivos del repositorio.

**Objetivo específico:** OE3 (flujo completo con web). Apoya OE4, porque deja ver en la web las salidas de la IA que usa la evaluación.

## Qué cambia

- API: `GET /api/corridas/{corrida}/prompts`, con los mensajes de `prompts/` en orden y, en cada uno, las respuestas de `respuestas/` con su mismo número. Vale también para las corridas de la demo (`demo-<corrida>`).
- Web: pantalla nueva "Prompts" en `/prompts`, entre "Resultado" e "Informe" en la navegación, con el mismo selector de corrida. Muestra cada mensaje numerado (sistema, usuario o corrección) y, debajo y plegadas, las respuestas de la IA. Cada corrida de "Subir requisitos" enlaza a ella con "Ver prompts", también antes de ejecutarla.

## Capacidades

### Capacidades modificadas

- `api-backend`: ruta de los prompts de una corrida.
- `interfaz-web`: cuarta pantalla, "Prompts".

## Fuera de alcance

- Editar los prompts o reenviarlos al LLM desde la web.
- Dar formato Markdown a los prompts: se muestran como texto, tal como se enviaron.

## Impacto

- **Código:** `backend/src/req2model/api/corridas.py`, `web/src/`.
- **Datos:** ninguno. Se leen los archivos que ya guarda cada corrida.
- **Arquitectura:** no cambia; solo lee salidas guardadas, sin IA.
