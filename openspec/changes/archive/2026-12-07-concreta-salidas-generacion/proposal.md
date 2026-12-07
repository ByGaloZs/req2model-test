# Propuesta: concretar las salidas de la generación

**Responsable:** A, Mario Padilla. **Revisan:** los cuatro, porque modifica el contrato (`salidas-guardadas`).

## Por qué

`salidas-guardadas` fija qué archivos tiene cada corrida, pero no su forma interna en tres puntos que leen varias personas:

- `validacion.json` dice "lista de errores de cada intento" sin decir cómo se distingue un intento de otro.
- `respuestas/` dice "cada respuesta en bruto" sin nombres de archivo ni dónde van los argumentos de `submit_model`, que son la salida real del LLM en la rama herramienta.
- `meta.json` no prevé los campos que piden las specs de `generador-copilot` (`extraccion`, el aviso de modelo distinto) ni `max_intentos`, ni dice con qué validador se generó la corrida: una corrida validada con el doble que solo aplica el JSON Schema no se distingue de una validada con schema y reglas.

Al implementar `generador-copilot` hubo que elegir una forma. Para que `informe-web` (la pantalla "Resultado" muestra los errores de cada intento) y `evaluacion` (cuenta intentos y errores) lean lo mismo que escribe el generador, esa forma tiene que estar en el contrato y no solo en el diseño de un componente.

**Objetivo específico:** OE2 (diseño de la arquitectura: contrato entre etapas). Sirve también a OE3 y OE4, que consumen estas salidas.

## Qué cambia

- **`validacion.json`:** una lista con un objeto `{"intento": n, "errores": [...]}` por intento, en orden; `errores` en el formato de `descripcion-estructurada` y vacía en el intento válido. La generación puede añadir errores propios con `ruta` vacía: `sin_submit_model`, `sin_descripcion` y `json_invalido`.
- **`respuestas/`:** `NN-respuesta.md` con el texto del turno cuyo prompt es `prompts/NN-*.md`, y `NN-<herramienta>.json` con los argumentos en bruto de cada llamada a herramienta de ese turno (`NN-<herramienta>-k.json` si hubo varias).
- **`meta.json`:** campos opcionales `max_intentos` (rama herramienta), `extraccion` (rama referencia, `{"modelo": bool, "pruebas": bool}`) y `aviso_modelo` (rama referencia, cuando su modelo no coincide con el de las corridas de la herramienta). Los campos obligatorios comunes no cambian.
- **`meta.json`, campo `validador`:** obligatorio en la rama herramienta, `completo` (schema y reglas) o `solo_schema` (el doble). La evaluación no usa corridas con `solo_schema`.
- `salidas/README.md` se actualiza con lo mismo.

No cambia la versión del schema de la descripción ni ningún archivo obligatorio: las corridas que cumplen hoy `salidas-guardadas` solo pueden carecer de los campos opcionales.

## Capacidades

### Capacidades nuevas

Ninguna.

### Capacidades modificadas

- `salidas-guardadas`: se añaden cuatro requisitos (forma de la validación guardada, nombres de las respuestas guardadas, campos opcionales de los metadatos y validador de la corrida). Los requisitos que ya tiene no cambian.

## Fuera de alcance

- Resultados de ejecución e informe (`resultados/`, `informe.json`): no cambian.
- Cómo muestra la web la validación: es de `informe-web`; este cambio solo fija lo que lee.
- La interfaz del validador real (nombre de la función que inyecta el generador): es de `validador-y-transformacion`.

## Dependencias

- Se apoya en `contrato-descripcion` (archivado). Coincide con lo que ya implementa `generador-copilot` (ver su `design.md`, decisión 7).
- **Orden:** se archiva antes que `generador-copilot` e `informe-web`, para que ambos se archiven contra el contrato concretado.

## Impacto

- **Specs:** `openspec/specs/salidas-guardadas/spec.md` al archivar.
- **Documentación:** `salidas/README.md`.
- **Código:** ninguno en este cambio. `generador-copilot` ya escribe esta forma; `informe-web` debe leerla (sus corridas de ejemplo en `backend/tests/datos/salidas/` deben seguirla).
- **Equipo:** avisar a D (lee `validacion.json` y `meta.json`) y a B (métricas de `evaluacion`).
