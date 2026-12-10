# Resultados de la evaluación (enchufe)

Informe generado de forma determinista mediante `python -m req2model.evaluacion calcular` sin llamadas al LLM.

## Resumen experimental

- **Dispositivo:** `enchufe` (21 requisitos en `entradas/enchufe/requisitos.json` y 10 errores inyectados `E01`–`E10`).
- **Modelo y repeticiones:** `gpt-6-luna` — 5 corridas de la rama `herramienta` y 5 de la rama `referencia` (110 ejecuciones en total sobre el simulador correcto y las 10 variantes con error).
- **Umbral de decisión:** la herramienta debe superar a la referencia en al menos **15 puntos porcentuales** (deteccion_errores y requisitos_verificados (>= 15.0 pp en ambas métricas principales)).

## Comparación global entre ramas

```mermaid
xychart-beta
    title "Herramienta vs. Referencia (enchufe, %)"
    x-axis ["Detección errores", "Validez SysML v2", "Cobertura", "Cumple en correcto"]
    y-axis "Porcentaje (%)" 0 --> 100
    bar [80.0, 100.0, 60.0, 60.0]
    bar [46.0, 20.0, 70.5, 55.2]
```

| Métrica | Tipo | Herramienta | Referencia | Diferencia |
|---|---|---|---|---|
| **Detección de errores inyectados** | Principal | 80.0 % (± 12.2) | 46.0 % (± 26.1) | **+34.0 pp** |
| **Requisitos verificados (revisión)** | Principal | 47.6 % (± 0.0) | 47.6 % (± 0.0) | **+0.0 pp** (gustavo: H 52.4 % / R 57.1 %, javier: H 42.9 % / R 38.1 %; acuerdo: H 90.5 %, R 81.0 %) |
| Cobertura estructural | Control | 60.0 % (± 2.6) | 70.5 % (± 2.1) | -10.5 pp |
| Requisitos que cumplen en `correcto` | Control | 60.0 % (± 2.6) | 55.2 % (± 25.8) | +4.8 pp |
| Validez del modelo SysML v2 (`sysmlpy`) | Control | 100.0 % (± 0.0) | 20.0 % (± 44.7) | **+80.0 pp** |
| Validez generación (1.er intento) | Control | 100.0 % (± 0.0) | no aplica | — |
| Validez generación (tras correcciones) | Control | 100.0 % (± 0.0) | no aplica | — |
| Expresabilidad (`sin_prueba` excluidos) | Control | 60.0 % (± 2.6) | no aplica | — |

## Detección por error inyectado

```mermaid
xychart-beta
    title "Corridas que detectan cada error (sobre 5)"
    x-axis ["E01", "E02", "E03", "E04", "E05", "E06", "E07", "E08", "E09", "E10"]
    y-axis "Corridas que lo detectan" 0 --> 5
    bar [5, 4, 4, 5, 5, 5, 0, 2, 5, 5]
    bar [4, 1, 0, 4, 4, 3, 2, 0, 3, 2]
```

| Error | Requisito afectado | Herramienta | Referencia |
|---|---|---|---|
| `E01` | REQ-001 (confirmar `POWER` en menos de 1 s) | 5 / 5 | 4 / 5 |
| `E02` | REQ-005 (apagar con `OFF`) | 4 / 5 | 1 / 5 |
| `E03` | REQ-006 (`TOGGLE` conmuta) | 4 / 5 | 0 / 5 |
| `E04` | REQ-007 (`1` y `0` equivalen a `ON` y `OFF`) | 5 / 5 | 4 / 5 |
| `E05` | REQ-008 (`RESULT` con el campo `POWER`) | 5 / 5 | 4 / 5 |
| `E06` | REQ-009 (la consulta vacía no cambia el estado) | 5 / 5 | 3 / 5 |
| `E07` | REQ-014 (`stat/enchufe/POWER` no retenido) | 0 / 5 | 2 / 5 |
| `E08` | REQ-010 (adoptar el `TelePeriod` recibido) | 2 / 5 | 0 / 5 |
| `E09` | REQ-002 (`STATE` con el campo `POWER`) | 5 / 5 | 3 / 5 |
| `E10` | REQ-013 (`Offline` al perder la conexión) | 5 / 5 | 2 / 5 |

> Nota: en la rama `referencia`, la prueba asociada a `REQ-008` usa un tiempo de espera de 2 s que coincide justo con el retardo introducido por `E01` (2 s), por lo que esa prueba concreta resulta inestable frente a `E01` sin alterar la detección global del error.

## Resultados por corrida

| Corrida | Rama | Detección | Cobertura | Cumple (`correcto`) | SysML v2 (`sysmlpy`) |
|---|---|---|---|---|---|
| `20261207-1718-enchufe-herramienta-1` | herramienta | 90.0 % | 61.9 % | 61.9 % | sí |
| `20261207-1748-enchufe-herramienta-1` | herramienta | 80.0 % | 57.1 % | 57.1 % | sí |
| `20261207-1748-enchufe-herramienta-2` | herramienta | 90.0 % | 57.1 % | 57.1 % | sí |
| `20261207-1748-enchufe-herramienta-3` | herramienta | 80.0 % | 61.9 % | 61.9 % | sí |
| `20261207-1748-enchufe-herramienta-4` | herramienta | 60.0 % | 61.9 % | 61.9 % | sí |
| `20261207-1719-enchufe-referencia-1` | referencia | 60.0 % | 71.4 % | 66.7 % | no |
| `20261207-1751-enchufe-referencia-1` | referencia | 60.0 % | 71.4 % | 71.4 % | sí |
| `20261207-1751-enchufe-referencia-2` | referencia | 60.0 % | 66.7 % | 66.7 % | no |
| `20261207-1751-enchufe-referencia-3` | referencia | 0.0 % | 71.4 % | 9.5 % | no |
| `20261207-1751-enchufe-referencia-4` | referencia | 50.0 % | 71.4 % | 61.9 % | no |

## Generalización: comparación enchufe vs. cerradura

- **Dispositivo de generalización:** `cerradura` (11 requisitos en `entradas/cerradura/requisitos.json` y 6 errores inyectados `E01`–`E06`).
- **Modelo y repeticiones (`cerradura`):** `gpt-6-luna` — 5 corridas de `herramienta` y 5 de `referencia` (70 ejecuciones en total).

```mermaid
xychart-beta
    title "Generalización Enchufe vs. Cerradura (%)"
    x-axis ["Detección (H)", "Detección (R)", "SysML v2 (H)", "SysML v2 (R)"]
    y-axis "Porcentaje (%)" 0 --> 100
    bar [80.0, 46.0, 100.0, 20.0]
    bar [80.0, 96.7, 100.0, 0.0]
```

| Métrica | Tipo | Enchufe (Herramienta) | Enchufe (Referencia) | Cerradura (Herramienta) | Cerradura (Referencia) |
|---|---|---|---|---|---|
| **Detección de errores inyectados** | Principal | 80.0 % (± 12.2) | 46.0 % (± 26.1) | 80.0 % (± 7.5) | 96.7 % (± 7.5) |
| **Requisitos verificados (revisión)** | Principal | 47.6 % (± 0.0) | 47.6 % (± 0.0) | 50.0 % (± 0.0) | 81.8 % (± 0.0) |
| Cobertura estructural | Control | 60.0 % (± 2.6) | 70.5 % (± 2.1) | 78.2 % (± 8.1) | 90.9 % (± 0.0) |
| Requisitos que cumplen en `correcto` | Control | 60.0 % (± 2.6) | 55.2 % (± 25.8) | 70.9 % (± 10.0) | 89.1 % (± 4.1) |
| Validez del modelo SysML v2 (`sysmlpy`) | Control | 100.0 % (± 0.0) | 20.0 % (± 44.7) | 100.0 % (± 0.0) | 0.0 % (± 0.0) |
| Validez generación (1.er intento) | Control | 100.0 % (± 0.0) | no aplica | 60.0 % (± 54.8) | no aplica |
| Validez generación (tras correcciones) | Control | 100.0 % (± 0.0) | no aplica | 100.0 % (± 0.0) | no aplica |
| Expresabilidad (`sin_prueba` excluidos) | Control | 60.0 % (± 2.6) | no aplica | 78.2 % (± 8.1) | no aplica |

> Revisores (`cerradura`): gustavo: H 54.5 % / R 90.9 %, javier: H 45.5 % / R 72.7 %; acuerdo: H 90.9 %, R 81.8 %.

### Detección por error inyectado (cerradura)

```mermaid
xychart-beta
    title "Corridas de cerradura que detectan cada error (sobre 5)"
    x-axis ["E01", "E02", "E03", "E04", "E05", "E06"]
    y-axis "Corridas que lo detectan" 0 --> 5
    bar [5, 5, 0, 5, 5, 4]
    bar [5, 4, 5, 5, 5, 5]
```

| Error | Requisito afectado | Herramienta | Referencia |
|---|---|---|---|
| `E01` | REQ-001 (`LOCKED` en menos de 3 s) | 5 / 5 | 5 / 5 |
| `E02` | REQ-008 (ignorar órdenes sin el código correcto) | 5 / 5 | 4 / 5 |
| `E03` | REQ-004 (estado retenido) | 0 / 5 | 5 / 5 |
| `E04` | REQ-006 (`offline` al perder la conexión) | 5 / 5 | 5 / 5 |
| `E05` | REQ-003 (estado intermedio) | 5 / 5 | 5 / 5 |
| `E06` | REQ-007 (ignorar acciones desconocidas) | 4 / 5 | 5 / 5 |

### Resultados por corrida (cerradura)

| Corrida | Rama | Detección | Cobertura | Cumple (`correcto`) | SysML v2 (`sysmlpy`) |
|---|---|---|---|---|---|
| `20261208-2155-cerradura-herramienta-1` | herramienta | 83.3 % | 72.7 % | 54.5 % | sí |
| `20261208-2155-cerradura-herramienta-2` | herramienta | 83.3 % | 72.7 % | 72.7 % | sí |
| `20261208-2155-cerradura-herramienta-3` | herramienta | 66.7 % | 90.9 % | 72.7 % | sí |
| `20261208-2155-cerradura-herramienta-4` | herramienta | 83.3 % | 72.7 % | 72.7 % | sí |
| `20261208-2155-cerradura-herramienta-5` | herramienta | 83.3 % | 81.8 % | 81.8 % | sí |
| `20261208-2158-cerradura-referencia-1` | referencia | 100.0 % | 90.9 % | 90.9 % | no |
| `20261208-2158-cerradura-referencia-2` | referencia | 83.3 % | 90.9 % | 90.9 % | no |
| `20261208-2158-cerradura-referencia-3` | referencia | 100.0 % | 90.9 % | 90.9 % | no |
| `20261208-2158-cerradura-referencia-4` | referencia | 100.0 % | 90.9 % | 81.8 % | no |
| `20261208-2158-cerradura-referencia-5` | referencia | 100.0 % | 90.9 % | 90.9 % | no |

### Hallazgos de generalización

- Generalización en detección de errores: en `cerradura`, la herramienta alcanza 80.0 % (+0.0 pp respecto a `enchufe`).
- Diferencia entre ramas en `cerradura`: herramienta (80.0 %) frente a referencia (96.7 %): -16.7 pp.
- La decisión sobre la hipótesis (hipótesis rechazada) no cambia: se toma únicamente con `enchufe`.

## Veredicto sobre la hipótesis

!!! failure "Hipótesis rechazada"
    **Decisión oficial (`enchufe`):** **Hipótesis rechazada** (deteccion_errores y requisitos_verificados (>= 15.0 pp en ambas métricas principales)).

    - En **detección de errores inyectados**, la herramienta alcanza **80.0 % (± 12.2)** frente a **46.0 % (± 26.1)** de la IA directa: diferencia de **+34.0 pp** (cumple el umbral de +15 pp).
    - En **validez formal del modelo SysML v2 (`sysmlpy`)**, las plantillas deterministas logran un **100.0 %** frente al **20.0 %** de la referencia.
    - En **requisitos verificados por una prueba correcta**, la herramienta obtiene **47.6 % (± 0.0)** frente a **47.6 % (± 0.0)**: diferencia de **+0.0 pp** (queda por debajo del umbral de +15 pp).
    - **Lectura conjunta:** en `enchufe` la herramienta sí mejora la detección de errores inyectados (+34.0 pp), pero no supera a la referencia en requisitos verificados (+0.0 pp). En `cerradura` la referencia queda por encima en ambas métricas principales: detección 96.7 % frente a 80.0 % y requisitos verificados 81.8 % frente a 50.0 %.
