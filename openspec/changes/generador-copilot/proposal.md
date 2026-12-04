# Propuesta: generador con el Copilot SDK

**Responsable:** A, Mario Padilla.

## Por qué

La etapa 1 es la única que usa IA: a partir de los requisitos y el contexto del dispositivo, el LLM produce la descripción estructurada y la corrige con los errores de la validación. La evaluación necesita además la referencia de IA directa con el mismo modelo y el mismo SDK.

**Objetivo específico:** OE3 (implementar el flujo). La referencia de IA directa sirve también a OE4.

## Qué cambia

- Paquete `backend/src/req2model/generacion/` con:
  - Un agente del Copilot SDK sin sus herramientas de serie, con la herramienta propia `submit_model` como única forma de entregar el resultado.
  - El bucle de corrección: `submit_model` valida la descripción y, si hay errores, se los devuelve al LLM, hasta un máximo de intentos (3 por defecto).
  - La referencia de IA directa: mismo modelo y SDK, mismo requisito y contexto y un ejemplo del formato de prueba; sin descripción estructurada, sin validación, sin bucle y sin herramientas.
  - El guardado de la corrida en `salidas/<corrida>/` según `salidas-guardadas` (prompts, respuestas, `meta.json` y, en la rama herramienta, `descripcion.json` y `validacion.json`).
  - Una orden `python -m req2model.generacion` para lanzar corridas de cualquiera de las dos ramas, con repeticiones.
- Pruebas con un cliente LLM falso, que corren en CI sin credenciales.

## Capacidades

### Capacidades nuevas

- `generacion-descripcion`: generación de la descripción con el agente restringido y el bucle de corrección.
- `referencia-ia-directa`: generación directa del modelo SysML v2 y las pruebas para la comparación.

### Capacidades modificadas

Ninguna.

## Fuera de alcance

- La validación con reglas (la hace `validador-y-transformacion`; aquí se inyecta).
- Generar SysML o pytest en la rama herramienta (lo hace la transformación).
- Ejecutar pruebas, calcular métricas o el informe.
- La normalización de requisitos escritos de forma libre y la cerradura.

## Dependencias

- **Contrato (`contrato-descripcion`):** `schemas/descripcion.schema.json`, el formato de errores, `entradas/` y `salidas-guardadas`.
- **Dependencia adicional, explícita:** el bucle de corrección necesita un validador. Mientras `validador-y-transformacion` no esté en `main`, se usa un doble que solo aplica el JSON Schema con `jsonschema` y devuelve errores en el formato del contrato. El validador real se inyecta en la integración; el generador no lo importa directamente.
- **Dependencia externa:** una cuenta de GitHub Copilot y el Copilot CLI para las corridas reales. Las corridas que use la evaluación las tiene que lanzar A antes del 8 de diciembre.

## Impacto

- **Código:** `backend/src/req2model/generacion/` y `backend/tests/generacion/`.
- **Dependencias:** `microsoft-copilot-sdk` con versión exacta (el paquete `github-copilot-sdk` está marcado como obsoleto) y regeneración de `requirements.lock`.
- **Datos:** corridas reales en `salidas/` (las de la herramienta y las de la referencia).
