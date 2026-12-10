# ADR 0003: demo en vivo con generación desde la web

- **Estado:** propuesto
- **Fecha:** 2026-12-10
- **Cambio OpenSpec:** `demo-en-vivo`

## Contexto

Para la presentación hay que enseñar el flujo completo, desde que la IA genera la descripción hasta el veredicto. Hasta ahora la generación solo se lanzaba desde la terminal, con el token de Copilot en la máquina de quien la lanza, y el backend no tenía credenciales: el sistema funciona sin ellas con las corridas guardadas.

Las corridas de `salidas/` son los datos de la evaluación. Las métricas de [Resultados](../resultados.md) salen de todas ellas, el servicio `flujo` ejecuta al arrancar las que no tienen informe y las reglas dicen que no se borran ni se editan.

## Decisión

1. **El backend puede generar, solo para la demo.** Si al levantar el sistema existe `COPILOT_GITHUB_TOKEN`, Compose se lo pasa únicamente al servicio `backend`, que puede lanzar una generación con el mismo código, modelo y SDK que la orden `python -m req2model.generacion`. Sin token, la generación aparece como no disponible y todo lo demás funciona igual: el arranque sigue sin necesitar credenciales.
2. **La demo vive en `demo/`, fuera de `salidas/`.** Las corridas generadas desde la web se guardan allí, con la misma estructura, y no se suben al repositorio. `listar()` solo lee `salidas/`, así que la evaluación y el servicio `flujo` no las ven. En la API se identifican con el prefijo `demo-`.
3. **La web puede reiniciar la demo**, pero solo dentro de `demo/`.
4. **La demo tiene su propio enchufe con error** (cambio `errores-en-la-web`). El backend no puede reiniciar contenedores, así que Compose levanta un segundo enchufe con un error fijo (`DEMO_ERROR`, por defecto `E03`) en un bróker aparte, `broker-con-error`, para que sus pruebas no alteren al enchufe correcto. Desde la web solo se ejecutan contra él corridas de la demo, después de ejecutarlas contra el enchufe correcto; las de `salidas/` siguen evaluándose con `python -m req2model.evaluacion ejecutar`. Las ejecuciones contra un mismo simulador van de una en una.

## Consecuencias

- La generación en vivo depende de la red y del servicio de Copilot, y gasta peticiones de la cuenta del token. Si falla durante la presentación, se pueden enseñar las corridas de `salidas/`, que ya están generadas.
- El token entra en el contenedor del backend. Se pasa por el entorno, no se escribe en ningún archivo del repositorio ni en las corridas, y el sistema se usa solo en local: no se publica en internet (el bróker no usa TLS).
- Las corridas generadas en la demo no cuentan para la evaluación. Si se quisiera usarlas, habría que generarlas en `salidas/` con la orden, con las reglas de la evaluación.
