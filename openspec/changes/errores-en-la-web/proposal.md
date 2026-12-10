# Propuesta: errores inyectados en la web y en la demo

**Responsable:** A, Mario Padilla. **Revisan:** D (Matteo Davidhi, API, web y ejecución) y B (Gustavo Lucca, métrica de detección).

## Por qué

El informe de la web solo muestra la ejecución contra el enchufe correcto, que dice si las pruebas son de fiar. La métrica principal de la hipótesis, la detección de errores inyectados, solo se ve en `docs/resultados.md` y en los archivos `resultados/E01.json…`. En la presentación hay que poder enseñar en la web qué errores detecta cada corrida y, en la demo, ejecutar una corrida recién generada contra un enchufe con un error para verlo en vivo, en la herramienta y en la IA directa.

**Objetivo específico:** OE3 (flujo completo con web). Hace visible en la web la métrica principal de OE4 sin cambiar cómo se calcula.

## Qué cambia

- API: `GET /api/corridas/{corrida}/errores`, con cada error inyectado del dispositivo (`simuladores/<dispositivo>/errores.md`) y si la corrida lo detecta, con la misma regla que `evaluacion`: una prueba que pasa contra `correcto` y falla o da error contra la variante.
- API: `POST /api/corridas/{corrida}/ejecutar?variante=E03` y `GET …/estado?variante=E03`, solo para corridas de la demo, solo para el error de la demo y después de ejecutarla contra el enchufe correcto. Escribe `resultados/E03.json`; no genera informe.
- API: las ejecuciones contra un mismo simulador esperan su turno (paso `espera`), para que dos corridas no se alteren entre sí.
- `GET /api/demo` dice cuál es el error de la demo y, para cada corrida, si lo detecta.
- Web: sección "Errores inyectados" en "Informe"; en la demo, el botón "Ejecutar con E03" y el resultado de la detección en cada corrida.
- `docker-compose.yml`: servicios `broker-con-error` y `enchufe-con-error` (el mismo simulador con `ENCHUFE_ERRORES=${DEMO_ERROR:-E03}`, en su propio bróker para no chocar con el enchufe correcto) y montaje de solo lectura de `simuladores/` en el backend.

## Capacidades

### Capacidades modificadas

- `api-backend`: detección por corrida, ejecución con error en la demo y turnos por simulador.
- `interfaz-web`: sección de errores en "Informe" y ejecución con error en la demo.
- `despliegue`: enchufe con error para la demo.

## Fuera de alcance

- Ejecutar con errores las corridas de `salidas/` desde la web: son los datos de la evaluación y se ejecutan con `python -m req2model.evaluacion ejecutar`.
- Elegir el error desde la web: se elige al levantar el sistema con `DEMO_ERROR`.
- Cambiar la métrica o el simulador.

## Impacto

- **Código:** `backend/src/req2model/api/`, `web/src/`, `docker-compose.yml`.
- **Datos:** ninguno en `salidas/`. Las ejecuciones con error de la demo quedan en `demo/` (fuera del repositorio).
- **Arquitectura:** amplía el [ADR 0003](../../../docs/adr/0003-demo-en-vivo.md) con el enchufe con error de la demo.
