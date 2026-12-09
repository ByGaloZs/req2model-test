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
| **Requisitos verificados (revisión)** | Principal | 47.6 % (± 0.0) | 47.6 % (± 0.0) | **+0.0 pp** (acuerdo entre revisores: herramienta 90.5 %, referencia 81.0 %) |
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

## Veredicto sobre la hipótesis

!!! failure "Hipótesis rechazada"
    **Decisión oficial:** **Hipótesis rechazada** (deteccion_errores y requisitos_verificados (>= 15.0 pp en ambas métricas principales)).

    - En **detección de errores inyectados**, la herramienta alcanza **80.0 % (± 12.2)** frente a **46.0 % (± 26.1)** de la IA directa: una ventaja de **+34.0 pp**, superando ampliamente el umbral de +15 pp con menos de la mitad de dispersión entre repeticiones.
    - En **validez formal del modelo SysML v2 (`sysmlpy`)**, las plantillas deterministas logran un **100.0 %** frente al **20.0 %** de la referencia.
    - En **requisitos verificados por una prueba correcta**, la herramienta obtiene **47.6 %** frente a **47.6 %** (**+0.0 pp**).
