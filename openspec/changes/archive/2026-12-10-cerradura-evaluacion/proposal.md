# Propuesta: evaluación con la cerradura

**Responsables:** C, Javier Lopez (requisitos y simulador de la cerradura); D, Matteo Davidhi (ejecución de la evaluación); B, Gustavo Lucca (métricas de generalización); A, Mario Padilla (corridas del LLM). Revisores: Gustavo Lucca y Javier Lopez.

## Por qué

OE4 pide evaluar la hipótesis "con requisitos no usados en el desarrollo". La cerradura, basada en el contrato MQTT de Home Assistant, es ese caso: se usa por primera vez cuando la herramienta ya está cerrada, para ver si los resultados del enchufe se mantienen con un dispositivo que no ha visto.

**Objetivo específico:** OE4 (evaluación de la hipótesis, análisis de generalización).

## Qué cambia

- `entradas/cerradura/requisitos.json` y `contexto.md`: unos 10 requisitos derivados de la [documentación MQTT Lock de Home Assistant](https://www.home-assistant.io/integrations/lock.mqtt/) (y de ETSI EN 303 645 para los de seguridad), con su fuente.
- `simuladores/cerradura/`: simulador en Python que reproduce ese comportamiento documentado, con entre 3 y 6 errores inyectados activables con `CERRADURA_ERRORES`.
- `broker/`: usuario `cerradura` y permisos de `pruebas` sobre sus temas.
- `docker-compose.yml`: servicio `cerradura` en un perfil `evaluacion`, para que el comando único no cambie.
- Evaluación: las mismas métricas que con el enchufe, calculadas para la cerradura e informadas en `docs/resultados.md` como análisis de generalización.

## Capacidades

### Capacidades nuevas

- `requisitos-cerradura`: requisitos de la cerradura y su trazabilidad a las fuentes.
- `simulador-cerradura`: simulador de la cerradura y sus errores inyectados.
- `evaluacion-generalizacion`: métricas de la cerradura y su comparación con las del enchufe.

### Capacidades modificadas

Ninguna.

## Fuera de alcance

- Cambiar el contrato, el schema, el vocabulario de pasos, el validador, las plantillas o los prompts para que la cerradura funcione mejor: invalidaría el análisis. Si algo no encaja, se informa como hallazgo.
- Usar la cerradura para decidir la hipótesis: la decisión se toma solo con el enchufe.
- El sensor Homie.

## Cuándo se aplica

**No antes del lunes 8 de diciembre**, cuando estén archivados `validador-y-transformacion`, `simulador-enchufe` y `generador-copilot` y estén guardadas las corridas del enchufe. Hasta entonces no se crea nada en `entradas/cerradura/` ni en `simuladores/cerradura/`, como exige `entrada-requisitos`.

## Dependencias

- **Contrato (`contrato-descripcion`):** `entrada-requisitos`, `salidas-guardadas` y el schema, sin cambios.
- **Dependencias adicionales, explícitas:**
  - La orden de generación de A, para lanzar las corridas de la cerradura en las dos ramas.
  - La evaluación de `evaluacion` (D): las órdenes `ejecutar` y `calcular` tienen que aceptar el dispositivo y su variable de errores (`CERRADURA_ERRORES`) en lugar de suponer el enchufe.
  - `docker-compose.yml` y el bróker los tocan antes C y D: este cambio se aplica con `informe-web` ya en `main`.

## Impacto

- **Datos:** `entradas/cerradura/`, corridas `salidas/*-cerradura-*`, revisiones de la cerradura en `evaluacion/revisiones/`.
- **Código:** `simuladores/cerradura/`, `broker/entrypoint.sh`, `broker/acl.plantilla`, `docker-compose.yml`, y el parámetro de dispositivo en `backend/src/req2model/evaluacion/`.
