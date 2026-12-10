# evaluacion-hipotesis Specification

## Purpose

Calcula de forma reproducible, sin IA, las métricas que deciden la hipótesis (requisitos verificados por una prueba correcta y errores inyectados detectados) y las métricas de control, comparando la herramienta con la referencia de IA directa.

## Requirements

### Requirement: Ejecución contra todas las variantes
La evaluación DEBE (MUST) ejecutar las pruebas de cada corrida del dispositivo contra la variante `correcto` y contra cada error de `simuladores/<dispositivo>/errores.md`, reiniciando el simulador con `ENCHUFE_ERRORES` para cada error, y guardar cada resultado en `resultados/<variante>.json`.

#### Scenario: Variantes completas
- **WHEN** hay 6 errores documentados y se evalúa una corrida
- **THEN** la corrida tiene 7 archivos en `resultados/`

### Requirement: Detección de errores inyectados
Un error DEBE (MUST) contar como detectado en una corrida si al menos una prueba que pasa contra `correcto` falla o da error contra esa variante; la métrica es el porcentaje de errores detectados por corrida.

#### Scenario: Prueba que ya fallaba
- **WHEN** la única prueba que falla contra `E03` también falla contra `correcto`
- **THEN** `E03` no cuenta como detectado

### Requirement: Requisitos verificados por una prueba correcta
La métrica DEBE (MUST) calcularse a partir de las revisiones de dos revisores en `evaluacion/revisiones/`, con una fila por requisito y las tres preguntas de la lista de comprobación; un requisito cuenta si tiene al menos una prueba que el revisor marca como correcta, y se informa el valor de cada revisor y su porcentaje de acuerdo.

#### Scenario: Revisores en desacuerdo
- **WHEN** un revisor marca correcta la prueba de REQ-005 y el otro no
- **THEN** se cuenta en el valor del primero y no en el del segundo, y el desacuerdo reduce el porcentaje de acuerdo

### Requirement: Métricas de control
La evaluación DEBE (MUST) calcular por rama la cobertura estructural, el porcentaje de generaciones válidas a la primera y tras las correcciones, el porcentaje de modelos SysML v2 que acepta sysmlpy y la expresabilidad (porcentaje de requisitos no marcados `sin_prueba`).

#### Scenario: Referencia sin descripción
- **WHEN** se calculan las métricas de la rama referencia
- **THEN** las de validez de la generación y expresabilidad aparecen como "no aplica"

### Requirement: Media, variación y decisión
La evaluación DEBE (MUST) informar cada métrica con la media y la desviación típica entre repeticiones por rama, y aceptar la hipótesis solo si la herramienta supera a la referencia en al menos 15 puntos porcentuales en las dos métricas principales; en otro caso DEBE (MUST) rechazarla, y en ambos casos generar el informe.

#### Scenario: Mejora en una sola métrica
- **WHEN** la herramienta supera a la referencia en 20 puntos en detección de errores y en 10 en requisitos verificados
- **THEN** la decisión es "hipótesis rechazada" y `docs/resultados.md` muestra ambas diferencias

### Requirement: Reproducibilidad
`python -m req2model.evaluacion calcular` DEBE (MUST) producir `evaluacion/resultados.json` y `docs/resultados.md` idénticos a partir de las mismas carpetas `salidas/` y `evaluacion/revisiones/`, sin llamar al LLM.

#### Scenario: Recalcular sin credenciales
- **WHEN** alguien sin cuenta de Copilot ejecuta la orden sobre el repositorio
- **THEN** obtiene los mismos resultados que el equipo
