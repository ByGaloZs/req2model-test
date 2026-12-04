# Plan de trabajo en paralelo

Cómo nos repartimos el trabajo del 4 al 10 de diciembre de 2026 para que cada persona avance en su componente sin esperar el código de las demás. La regla es sencilla: **primero acordamos el contrato, y después cada uno trabaja contra el contrato y contra dobles** (ejemplos hechos a mano).

La arquitectura no cambia: la de [`AGENTS.md`](https://github.com/ByGaloZs/req2model-test/blob/main/AGENTS.md) y el [ADR 0001](adr/0001-estructura-del-repositorio.md).

## Reparto

| Persona | Cambio OpenSpec | Qué hace | Trabaja contra | Carpetas |
|---|---|---|---|---|
| A: Mario Padilla | `generador-copilot` | Agente del Copilot SDK sin herramientas de serie, con `submit_model`; bucle de corrección con máximo de intentos; referencia de IA directa; corridas reales | El schema y un cliente LLM falso | `backend/src/req2model/generacion/` |
| B: Gustavo Lucca | `validador-y-transformacion` | Validación con schema y reglas; plantillas SysML v2 (`verification def` / `verify`) y pytest; biblioteca de pasos MQTT | El ejemplo a mano y un bróker MQTT en memoria | `backend/src/req2model/validacion/`, `backend/src/req2model/transformacion/` |
| C: Javier Lopez | `simulador-enchufe` | Usuarios y ACL del bróker; simulador del enchufe; unos 20 requisitos con fuente; errores inyectados | El contrato del enchufe y un cliente MQTT escrito a mano | `simuladores/enchufe/`, `broker/`, `entradas/enchufe/` |
| D: Matteo Davidhi | `informe-web` | Ejecución de pruebas, informe, API, las tres pantallas, comando único y CI | Corridas de ejemplo hechas a mano | `backend/src/req2model/ejecucion/`, `backend/src/req2model/api/`, `web/` |
| D: Matteo Davidhi | `evaluacion` (ejecución) | Ejecución de las pruebas de cada corrida contra todas las variantes del simulador; resultados finales | Un ejecutor de órdenes falso | `backend/src/req2model/evaluacion/ejecutar.py` |
| B: Gustavo Lucca | `evaluacion` (métricas) | Desde el día 6 o 7: métricas de la hipótesis, referencia frente a herramienta, acuerdo de los revisores y decisión | Corridas sintéticas con valores calculados a mano | `backend/src/req2model/evaluacion/metricas.py`, `evaluacion/` |
| C: Javier Lopez, con A, B y D | `cerradura-evaluacion` | Desde el lunes 8: requisitos y simulador de la cerradura (C), sus corridas (A), su ejecución (D) y las métricas de generalización (B) | La documentación MQTT Lock de Home Assistant y un cliente MQTT escrito a mano | `entradas/cerradura/`, `simuladores/cerradura/`, `broker/` |

Mario Padilla hace A, Gustavo Lucca B, Javier Lopez C y Matteo Davidhi D. Gustavo y Javier son además los dos revisores de las pruebas para la métrica "requisitos verificados por una prueba correcta": ninguno ha escrito el generador ni el informe.

### Carga de trabajo

| Persona | Tareas | Dónde está el riesgo |
|---|---|---|
| Mario Padilla | 18 (7 del contrato, ya casi hecho; 10 del generador; 1 de corridas de la cerradura) | El Copilot SDK y las corridas reales del día 8 |
| Gustavo Lucca | 12 (8 del validador y la transformación; 4 de métricas) y revisiones | Densidad técnica al principio |
| Javier Lopez | 10 (6 del simulador del enchufe; 4 de la cerradura) y revisiones | Investigar y escribir unos 30 requisitos con fuente |
| Matteo Davidhi | 11 (7 de informe y web; 2 de ejecución de la evaluación; 2 de la cerradura compartidas) | Integración del día 7 y ejecución del día 8 |

## El contrato

El cambio `contrato-descripcion` se hace primero y lo revisan los cuatro antes de aplicarlo. Fija:

| Qué | Dónde | Lo usan |
|---|---|---|
| JSON Schema de la descripción (partes, temas, mensajes, estados, requisitos con marca `sin_prueba` y verificaciones con el vocabulario cerrado de pasos) | `schemas/descripcion.schema.json` | A, B |
| Reglas de coherencia y formato de errores (`ruta`, `codigo`, `mensaje`) | spec `descripcion-estructurada` | A, B |
| Ejemplo a mano del enchufe (4 requisitos, uno `sin_prueba`) | `ejemplos/enchufe.descripcion.json` | A, B, D |
| Formato de requisitos y contexto de entrada | `entradas/<dispositivo>/` | A, C, D |
| Temas, mensajes, usuarios, ACL, tema de control y errores inyectados del enchufe | spec `contrato-enchufe` | B, C |
| Estructura de las corridas, resultados, informe y nombres trazables (`REQ_NNN`, `VER_NNN`, `test_VER_NNN` con `@pytest.mark.verifica`) | `salidas/<corrida>/`, spec `salidas-guardadas` | A, B, D |

El contrato está en `main` desde el 4 de diciembre (cambio archivado en `openspec/changes/archive/2026-12-04-contrato-descripcion/`). **A partir de ahora, el contrato solo cambia con un cambio OpenSpec nuevo que revisan los cuatro.**

## Dobles mientras los demás no terminan

| Persona | Doble que usa | Lo sustituye en la integración |
|---|---|---|
| A | `ClienteLLMFalso` con respuestas preparadas desde el ejemplo; validador que solo aplica el schema | Copilot SDK real; validador de B (se inyecta) |
| B | `ejemplos/enchufe.descripcion.json`; bróker MQTT en memoria | Corridas de A; bróker y simulador reales |
| C | Cliente paho escrito a mano con el usuario `pruebas` | Pruebas generadas por B |
| D | Corridas de ejemplo en `backend/tests/datos/salidas/` con modelo y pruebas escritos a mano | Corridas de A transformadas por B y ejecutadas contra el simulador de C |

## Reglas de carpetas y archivos compartidos

- Cada persona solo escribe en sus carpetas de la tabla de reparto y en las specs de su cambio.
- Cada cambio tiene sus propias capacidades en `openspec/specs/`. Solo `informe-web` añade requisitos a specs que ya existen (`interfaz-web`, `api-backend` y `despliegue`), y nadie más las toca.
- Archivos que tocan varias personas:

| Archivo | Quién lo toca | Regla |
|---|---|---|
| `backend/pyproject.toml` y `requirements.lock` | Contrato, A, B | Cada uno añade sus dependencias con versión exacta. Si hay conflicto en el `.lock`, no se arregla a mano: se hace rebase y se regenera con la orden de su cabecera. |
| `docker-compose.yml` y `.github/workflows/ci.yml` | C, después D | C añade el servicio `enchufe` y el trabajo `simuladores`. D toca estos archivos solo después de que `simulador-enchufe` esté en `main`. |
| `entradas/enchufe/requisitos.json` | Contrato, después C | El contrato crea los 4 requisitos del ejemplo y C los amplía a unos 20. |
| `mkdocs.yml` | Contrato, D | Solo se añaden entradas a `nav`. |

- La cerradura de Home Assistant no se usa en nada durante el desarrollo. El cambio `cerradura-evaluacion` no se aplica antes del lunes 8 y su propuesta solo enlaza a la documentación, sin requisitos ni temas concretos. Durante su evaluación no se ajustan el contrato, los prompts ni las plantillas.

## Calendario

| Día | Qué |
|---|---|
| Jue 4 dic | PR de las seis propuestas. Los cuatro revisan el contrato. |
| Vie 5 dic (mañana) | Se aplica y archiva `contrato-descripcion`. Lo aplica Mario Padilla, autor de la propuesta. Cada persona revisa la propuesta de otra. |
| Vie 5 – dom 7 dic | Cada persona aplica su cambio contra el contrato y sus dobles, con PR y CI en verde. Gustavo empieza las métricas de `evaluacion` cuando termine el validador. |
| **Dom 7 dic, 18:00** | **Hito de integración** (abajo). |
| Lun 8 dic | A lanza las corridas reales del enchufe en las dos ramas. D ejecuta la evaluación del enchufe. Gustavo y Javier revisan por separado las pruebas de una corrida de cada rama. C empieza `cerradura-evaluacion` (requisitos y simulador). |
| Mar 9 dic | A lanza las corridas de la cerradura y D calcula la generalización. Resultados en `docs/resultados.md`, documentación y archivado de los últimos cambios. |
| Mié 10 dic | Entrega. |

## Hito de integración: domingo 7 de diciembre, 18:00

Objetivo: el flujo completo de punta a punta con **un solo requisito** (REQ-001: encender y confirmar en menos de 1 s), con el comando único y sin credenciales.

1. Una corrida de la rama herramienta en `salidas/` con la descripción del ejemplo reducida a REQ-001 (generada por A si ya hay credenciales; si no, copiada del ejemplo).
2. La validación de B la acepta y la transformación genera `modelo.sysml` y `pruebas/test_enchufe.py`.
3. `docker compose up --build` levanta el bróker, el simulador de C y el backend; el servicio `flujo` de D ejecuta la prueba contra el simulador correcto y genera `informe.json`.
4. La web muestra REQ-001 como *cumple*, enlazado a `VER_001` y a `test_VER_001`.
5. Con `ENCHUFE_ERRORES` activando el error de retardo, la misma prueba falla.

Si algo no encaja, se corrige ese día. Si el problema está en el contrato, se abre un cambio del contrato en lugar de parchearlo en un componente.

## Orden de archivado

Uno a uno, siempre con `main` actualizado (`git checkout main && git pull`) y después de fusionar la PR de implementación:

1. `contrato-descripcion`: todos dependen de él.
2. `validador-y-transformacion`: fija las pruebas generadas que ejecutan C y D en la integración.
3. `simulador-enchufe`: libera `docker-compose.yml` y el CI para D.
4. `generador-copilot`: necesita el validador real en `main` para la integración.
5. `informe-web`: modifica specs existentes; el último de OE3.
6. `evaluacion`: con los resultados del enchufe.
7. `cerradura-evaluacion`: con la comparación de generalización; es el último.

## Issues propuestas

No están creadas; esta es la lista para crearlas en GitHub.

| # | Título | Cambio | Responsable | Milestone |
|---|---|---|---|---|
| 1 | Contrato de la descripción estructurada, del enchufe y de las salidas | `contrato-descripcion` | Mario Padilla (revisan los cuatro) | OE2 - Diseño de la arquitectura |
| 2 | Generador con el Copilot SDK y referencia de IA directa | `generador-copilot` | A: Mario Padilla | OE3 - Implementación |
| 3 | Validador y transformación a SysML v2 y pytest | `validador-y-transformacion` | B: Gustavo Lucca | OE3 - Implementación |
| 4 | Simulador del enchufe, ACL del bróker y requisitos | `simulador-enchufe` | C: Javier Lopez | OE3 - Implementación |
| 5 | Ejecución, informe, web y comando único | `informe-web` | D: Matteo Davidhi | OE3 - Implementación |
| 6 | Evaluación de la hipótesis | `evaluacion` | D: Matteo Davidhi (ejecución) y B: Gustavo Lucca (métricas) | OE4 - Evaluación de la hipótesis |
| 7 | Evaluación con la cerradura (generalización) | `cerradura-evaluacion` | C: Javier Lopez (con A, B y D) | OE4 - Evaluación de la hipótesis |

## Prioridades y lo que queda fuera

1. **Enchufe de punta a punta y decisión de la hipótesis** (OE3 y OE4): lo primero.
2. **Cerradura** (`cerradura-evaluacion`): necesaria para el criterio de OE4 "con requisitos no usados en el desarrollo", pero no decide la hipótesis. Si no diera tiempo a su simulador, se informan solo las métricas que no necesitan ejecución (incluida la revisión de los dos revisores) y la falta de la detección de errores se cuenta como limitación.
3. **Sensor Homie:** fuera de esta entrega.

- **OE1 (estado del arte):** ya está en el planteamiento; no tiene cambio en este plan.
