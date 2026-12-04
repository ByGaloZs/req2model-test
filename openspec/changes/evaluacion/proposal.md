# Propuesta: evaluación de la hipótesis

**Responsables:** D, Matteo Davidhi (ejecución contra las variantes y resultados finales, `req2model/evaluacion/ejecutar.py`); B, Gustavo Lucca (cálculo de métricas y decisión, `req2model/evaluacion/metricas.py`). Revisores de las pruebas: Gustavo Lucca y Javier Lopez.

## Por qué

El proyecto tiene que aceptar o rechazar la hipótesis con datos: comparar la herramienta con la misma IA usada directamente, en requisitos verificados por una prueba correcta y en errores inyectados detectados, con varias repeticiones porque el LLM varía. Si los cálculos se hacen a mano el último día, no son reproducibles.

**Objetivo específico:** OE4 (evaluar la hipótesis).

## Qué cambia

- `backend/src/req2model/evaluacion/` (subpaquete nuevo, sin IA):
  - Una orden que ejecuta las pruebas de cada corrida contra la variante correcta y contra cada error inyectado, reiniciando el simulador con `docker compose`.
  - Una orden que calcula las métricas principales y de control, con media y desviación típica por rama.
  - La decisión sobre la hipótesis.
- `evaluacion/revisiones/`: plantilla CSV con la lista de comprobación de los dos revisores y cálculo del acuerdo entre ellos.
- `docs/resultados.md`: informe de resultados generado, con el procedimiento, las métricas y la decisión, enlazado en la documentación.

## Capacidades

### Capacidades nuevas

- `evaluacion-hipotesis`: cálculo reproducible de las métricas de la hipótesis y de su decisión.

### Capacidades modificadas

Ninguna.

## Fuera de alcance

- Lanzar las corridas del LLM (las lanza `generador-copilot`).
- Implementar errores inyectados (los define `simulador-enchufe`).
- La revisión manual de las pruebas: la hacen dos personas del equipo; aquí solo se recogen y se calculan.
- El análisis de generalización con la cerradura: lo cubre el cambio `cerradura-evaluacion`, que se aplica a partir del lunes 8.

## Dependencias

- **Contrato (`contrato-descripcion`):** `salidas-guardadas` (corridas, resultados y nombres trazables) y `ENCHUFE_ERRORES` de `contrato-enchufe`.
- **Dependencias adicionales, explícitas:**
  - Las corridas reales de ambas ramas, que lanza A antes del 8 de diciembre.
  - La lista de errores inyectados de C (`simuladores/enchufe/errores.md`).
  - La orden de ejecución de `informe-web` (mismo responsable).
  - El tiempo de los dos revisores, Gustavo Lucca y Javier Lopez, para revisar una corrida de cada rama el lunes 8.
  - Dentro del cambio: el cálculo (Gustavo) y la ejecución (Matteo) solo comparten los archivos de `salidas/` y `evaluacion/revisiones/`; cada uno escribe en su módulo.
  - La cerradura para el análisis de generalización va en `cerradura-evaluacion`, que necesita que las órdenes de este cambio acepten el dispositivo y su variable de errores.

## Impacto

- **Código:** `backend/src/req2model/evaluacion/` y sus pruebas.
- **Datos:** `evaluacion/revisiones/`, `evaluacion/resultados.json`, `docs/resultados.md` (y su entrada en `mkdocs.yml`).
