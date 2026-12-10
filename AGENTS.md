# AGENTS.md

Guía para asistentes de código (GitHub Copilot, opencode u otros) que trabajen en este repositorio.

## Qué es el proyecto

`req2model-test` es una herramienta web que, a partir de los requisitos de un dispositivo IoT que se comunica por MQTT, genera un modelo SysML v2 y pruebas ejecutables con trazabilidad requisito-modelo-prueba. Es el proyecto final (Tema 5) de Digitalización de Ingeniería de Sistemas Complejos, UC3M. Entrega: 10 de diciembre de 2026.

Antes de proponer cambios, lee:

- `docs/que-vamos-a-hacer.md`: la idea y el alcance.
- `docs/00-planteamiento.md`: hipótesis, objetivos (OE1–OE4), estado del arte y propuesta.
- `openspec/specs/`: el comportamiento acordado de cada capacidad.

## Arquitectura (no cambiar sin un ADR)

El flujo tiene cuatro etapas. **Solo la primera usa IA.**

1. **Generación (IA):** el LLM, a través del Copilot SDK, produce una descripción estructurada en JSON (partes, temas, mensajes, estados, requisitos y verificaciones como secuencias de pasos). No escribe SysML ni código de pruebas.
2. **Validación (sin IA):** JSON Schema y reglas. Los errores se devuelven al LLM, con un número máximo de intentos.
3. **Transformación (sin IA):** plantillas fijas generan el modelo SysML v2 (`verification def` / `verify`) y las pruebas pytest desde la misma descripción.
4. **Ejecución e informe (sin IA):** pytest contra el dispositivo simulado (bróker Mosquitto). El veredicto lo da la ejecución, nunca el LLM.

Reglas que se derivan de esto:

- No uses el LLM para validar, transformar, ejecutar ni decidir si una prueba pasa.
- Las pruebas solo pueden usar el vocabulario cerrado de pasos (publicar, esperar mensaje con plazo, comprobar que no llega mensaje, comparar contenido, periodicidad, last will, estado previo, conexión sin credenciales o tema no permitido). Si un requisito no cabe, se marca como "sin prueba"; no se inventa una prueba.
- El agente del Copilot SDK se ejecuta sin sus herramientas de serie (no edita archivos ni ejecuta comandos). Entrega su resultado mediante la herramienta propia `submit_model`.
- La referencia de comparación (la IA directa) usa el mismo modelo y el mismo SDK que la herramienta.
- Las salidas del LLM (descripción, modelo, pruebas, prompts, modelo y versión del LLM, fecha) se guardan en el repositorio. El pipeline debe funcionar sin credenciales de Copilot usando esas salidas.

## Stack

- Python 3.12: backend con FastAPI, validador, transformación, simuladores y pruebas con pytest.
- React con Vite para la web (cuatro pantallas: subir requisitos, resultado, prompts e informe).
- Docker Compose: web, backend, Mosquitto (usuario, contraseña y ACL, sin TLS) y dispositivos simulados.
- MkDocs con Material para la documentación en GitHub Pages.
- Fija las versiones de todas las dependencias e imágenes.

## Alcance

- Caso principal: enchufe inteligente según la documentación MQTT de Tasmota, con requisitos de seguridad básica de ETSI EN 303 645.
- Caso de evaluación: cerradura según el contrato MQTT de Home Assistant. **No la uses durante el desarrollo** (ni requisitos ni simulador como ejemplo): sirve para medir la generalización.
- Fuera de alcance: TLS, ReqIF, hardware real, otros protocolos.

## Cómo trabajar

- Todo cambio de comportamiento pasa por OpenSpec: propuesta en `openspec/changes/`, implementación y archivado. Las decisiones de arquitectura llevan un ADR en `docs/adr/`.
- Escribe la documentación y los mensajes de commit en español.
- Mensajes de commit con prefijo de tipo (`feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`).
- No hagas commits ni push a menos que el usuario lo pida. Si lo pide, el commit va solo con la identidad del usuario: sin co-autores, trailers ni firmas de herramientas de IA (tampoco en PRs ni en archivos).
- No subas claves, tokens ni archivos `.env`. El repositorio es público.
- No subas los PDF del enunciado ni copias de documentos con licencia (por ejemplo, ETSI); enlaza a la fuente oficial.
