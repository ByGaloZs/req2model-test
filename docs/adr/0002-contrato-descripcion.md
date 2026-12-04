# ADR 0002: contrato de la descripción estructurada y carpetas de datos

- **Estado:** aceptado
- **Fecha:** 2026-12-04
- **Cambio OpenSpec:** `contrato-descripcion`

## Contexto

Cuatro personas construyen a la vez el generador (A), el validador y la transformación (B), el simulador del enchufe (C) y la ejecución con el informe y la web (D) (ver el [plan de trabajo](../plan-de-trabajo.md)). Cada etapa consume lo que produce la anterior. Si el formato de esos datos no está fijado, nadie puede avanzar sin esperar el código de los demás, y los componentes no encajan en la integración.

Restricciones:

- Solo la generación usa IA. El LLM produce una descripción en JSON, no SysML ni código de pruebas (ver [`AGENTS.md`](https://github.com/ByGaloZs/req2model-test/blob/main/AGENTS.md)).
- Las pruebas solo pueden usar el vocabulario cerrado de pasos. Un requisito que no cabe se marca como "sin prueba".
- Las salidas del LLM se guardan en el repositorio, y el pipeline funciona sin credenciales de Copilot.
- La cerradura de Home Assistant no se usa durante el desarrollo.

## Decisión

1. **El contrato está escrito como datos, no en prosa.** Consta de:

    - [`schemas/descripcion.schema.json`](https://github.com/ByGaloZs/req2model-test/blob/main/schemas/descripcion.schema.json): JSON Schema draft 2020-12 de la descripción. Recoge partes, temas, mensajes, estados, requisitos (con la marca `sin_prueba`) y verificaciones como secuencias de los nueve tipos de paso.
    - [`ejemplos/enchufe.descripcion.json`](https://github.com/ByGaloZs/req2model-test/blob/main/ejemplos/enchufe.descripcion.json): ejemplo hecho a mano con 4 requisitos, uno marcado `sin_prueba`.

    El CI comprueba que el ejemplo valida contra el schema (`backend/tests/test_contrato.py`).

2. **Specs del contrato.** Las cuatro specs del cambio fijan lo que el schema no expresa:

    - `descripcion-estructurada`: reglas de coherencia y errores de validación con `ruta`, `codigo` estable y `mensaje`.
    - `entrada-requisitos`: formato de los requisitos de entrada.
    - `contrato-enchufe`: temas MQTT, usuarios, ACL, el tema de control `sim/enchufe/control` y los errores inyectados del enchufe.
    - `salidas-guardadas`: estructura de las corridas y nombres trazables (`REQ_NNN`, `VER_NNN`, `test_VER_NNN` con `@pytest.mark.verifica`).

3. **Pasos con temas literales.** Cada paso lleva el tema MQTT tal cual, no una referencia al `id` de `temas`. La plantilla de pytest lo copia directamente y la regla `tema_no_declarado` impide que la IA invente temas.
4. **Versionado del schema.** El schema lleva `version` (`"1.0"`). Después de archivar este cambio, el contrato solo cambia con un cambio OpenSpec nuevo que revisan los cuatro. Ampliar el vocabulario de pasos o añadir campos sube la versión menor (`1.1`). Quitar o renombrar campos sube la mayor (`2.0`). Cada versión actualiza el schema, el ejemplo y las specs en el mismo cambio.
5. **Carpetas de datos en la raíz del repositorio:**

    ```
    schemas/    schema de la descripción
    ejemplos/   descripciones hechas a mano (dobles para B y D)
    entradas/   requisitos.json y contexto.md de cada dispositivo
    salidas/    corridas guardadas (prompts, respuestas, descripción, modelo, pruebas, resultados, informe)
    ```

    Van en la raíz porque las usan varias etapas, el simulador y la evaluación, no solo el backend.
6. **`REQ2MODEL_RAIZ`.** El backend localiza esas carpetas con la variable de entorno `REQ2MODEL_RAIZ`. Por defecto vale la raíz del repositorio. En Docker se montan como volumen; ese montaje lo añade el cambio `informe-web` cuando modifique `docker-compose.yml`.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Describir el contrato solo en prosa en las specs | Cada persona lo interpretaría a su manera. Un schema y un ejemplo reales se revisan y se prueban en CI. |
| Referencias por `id` en los pasos | Son más compactas, pero la transformación tendría que resolverlas y el JSON sería más difícil de revisar a mano. |
| Que el LLM escriba directamente SysML o pytest | Contradice la arquitectura: la salida de la IA no se podría validar con un schema ni transformar de forma determinista. |
| Guardar los datos dentro de `backend/` | El simulador y la evaluación también los usan. Las rutas quedarían ligadas a la estructura del paquete Python. |
| Pydantic como fuente del contrato | Ata el contrato a Python. Un JSON Schema se puede dar a la IA tal cual y validar desde cualquier lenguaje. |

## Consecuencias

- A, B, C y D trabajan contra `schemas/`, `ejemplos/` y las specs, con dobles, sin esperarse.
- Un cambio del contrato a mitad de semana afecta a todos. Por eso exige un cambio OpenSpec nuevo, revisado por los cuatro y con nueva versión del schema.
- Si un requisito no cabe en el vocabulario de pasos, se marca `sin_prueba` y se cuenta en la expresabilidad, en lugar de forzar una prueba.
- El simulador usa `TelePeriod` de 10 segundos por defecto en lugar de 300, para que las pruebas sean rápidas. Está documentado en `entradas/enchufe/contexto.md`.
- Añadir otro dispositivo solo requiere `entradas/<dispositivo>/` y su simulador, sin cambiar el schema ni el código de las etapas.
