# req2model-test

Herramienta web que genera, a partir de los requisitos de un dispositivo IoT que se comunica por MQTT, un modelo SysML v2 y pruebas ejecutables con trazabilidad requisito-modelo-prueba.

Proyecto final de Digitalización de Ingeniería de Sistemas Complejos (Máster en Ciencia y Tecnología Informática, UC3M), Tema 5: generación automática de modelos y pruebas desde requisitos.

**Planteamiento del problema:** https://bygalozs.github.io/req2model-test/00-planteamiento/

## Hipótesis

Si el modelo SysML v2 y las pruebas se generan a partir de una descripción estructurada intermedia, producida por IA y validada y transformada sin IA, entonces el porcentaje de requisitos verificados por una prueba correcta y el porcentaje de errores inyectados detectados son al menos 15 puntos porcentuales mayores, respecto a usar la misma IA directamente con un prompt simple para los mismos requisitos.

## Objetivo general

Desarrollar una herramienta web que, a partir de requisitos de dispositivos IoT sobre MQTT, genere con IA una descripción estructurada validada sin IA y derive de ella un modelo SysML v2 y pruebas ejecutables trazadas, para garantizar el enlace formal entre requisito, modelo y prueba que hoy se pierde al hacerlo a mano o con IA directa.

## Resultado

La hipótesis se evaluó con el enchufe inteligente (5 corridas de la herramienta y 5 de la IA directa, con el modelo `gpt-6-luna`, contra el simulador correcto y 10 errores inyectados). **Veredicto: hipótesis rechazada**, porque exige al menos 15 puntos porcentuales en las dos métricas principales y solo una los alcanza:

| Métrica principal | Herramienta | IA directa | Diferencia |
|---|---|---|---|
| Errores inyectados detectados | 80,0 % | 46,0 % | +34,0 pp |
| Requisitos verificados por una prueba correcta | 47,6 % | 47,6 % | +0,0 pp |

Los requisitos verificados los revisaron por separado Gustavo Lucca y Javier Lopez, sobre una corrida de cada rama. Con la cerradura, que no se usó durante el desarrollo, la IA directa queda por encima de la herramienta en las dos métricas principales. El informe completo, con las demás métricas, los errores uno a uno y las corridas, está en [Resultados de la evaluación](https://bygalozs.github.io/req2model-test/resultados/).

## Estado del proyecto

Entrega del 10 de diciembre de 2026. Está terminado:

- El flujo de cuatro etapas (generación con IA, validación, transformación a SysML v2 y pytest, ejecución e informe) y la web con sus cuatro pantallas (subir requisitos, resultado, prompts e informe).
- El enchufe como caso principal y la cerradura como caso de evaluación, con sus simuladores, requisitos y errores inyectados.
- Las corridas guardadas en [`salidas/`](salidas/README.md), la evaluación y los resultados publicados.

El alcance es el de [Qué vamos a hacer](https://bygalozs.github.io/req2model-test/que-vamos-a-hacer/): dispositivos IoT por MQTT simulados, sin TLS, sin ReqIF y sin hardware real.

## Para el equipo

- [`CONTRIBUTING.md`](CONTRIBUTING.md): cómo clonar el repositorio, instalar los requisitos (incluido OpenSpec), qué es OpenSpec y cómo lo usamos, y el flujo de trabajo con Git.
- [`AGENTS.md`](AGENTS.md): reglas de arquitectura y de trabajo para los asistentes de código.

## Ejecutar

Con Docker (Compose 2.17 o superior), desde la raíz del repositorio:

```bash
docker compose up --build
```

- Web: http://localhost:5173
- API del backend (OpenAPI): http://localhost:8000/api/docs
- Bróker MQTT: `localhost:1883` (con usuario y contraseña de prueba, ver `.env.example`)

No hacen falta credenciales de Copilot: el comando usa las salidas del LLM guardadas en `salidas/`. Con cuenta de Copilot se pueden regenerar, como explica [Cómo se generan las corridas](https://bygalozs.github.io/req2model-test/generacion/). Las pruebas y el desarrollo de cada componente están en [`CONTRIBUTING.md`](CONTRIBUTING.md).

Para recalcular el informe de resultados (sin llamadas al LLM), con el entorno del backend preparado como indica [`CONTRIBUTING.md`](CONTRIBUTING.md):

```bash
backend/.venv/bin/python -m req2model.evaluacion calcular
```

## Demo

Con el sistema levantado (`docker compose up --build`, ver arriba):

1. Abre http://localhost:5173/informe?corrida=20261207-1748-enchufe-herramienta-1 (también puedes elegir otra corrida guardada con el selector de la pantalla).
2. Consulta su informe: cada requisito aparece como *cumple*, *falla* o *sin prueba*, enlazado a su elemento del modelo SysML v2 (`VER_001`) y a su prueba (`test_VER_001`). Los requisitos que el vocabulario de pasos no puede expresar salen como *sin prueba*, no con una prueba inventada.
3. El mismo informe se puede pedir a la API:

```bash
curl http://localhost:8000/api/corridas/20261207-1748-enchufe-herramienta-1/informe
```

El modelo y las pruebas de cada corrida están en [`salidas/`](salidas/README.md).

> **Las corridas de la cerradura necesitan su simulador.** `docker compose up --build` solo arranca el del enchufe. La web también lista las corridas de la cerradura con su botón **Ejecutar**, pero sin su simulador se quedan en «En curso» sin terminar. Para ejecutarlas, levántalo antes con el perfil `evaluacion`:
>
> ```bash
> docker compose --profile evaluacion up -d --build --wait cerradura
> ```
>
> Para levantar de una vez todo el sistema con los dos simuladores, el del enchufe y el de la cerradura:
>
> ```bash
> docker compose --profile evaluacion up --build --wait
> ```
>
> Más detalles en [Cómo se generan las corridas](https://bygalozs.github.io/req2model-test/generacion/).
>
> **Ejecutar reescribe el informe y los resultados de la corrida** en `salidas/`. Si no quieres conservar el cambio, restáuralo con `git checkout -- salidas/<corrida>`.
