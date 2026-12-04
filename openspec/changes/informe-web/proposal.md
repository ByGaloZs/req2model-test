# Propuesta: ejecución, informe y web

**Responsable:** D, Matteo Davidhi.

## Por qué

El veredicto de cada requisito lo tiene que dar la ejecución de su prueba contra el dispositivo simulado, nunca el LLM, y el resultado tiene que verse en la web con su trazabilidad. Además, OE3 exige que un solo comando levante el sistema y ejecute el flujo sin credenciales.

**Objetivo específico:** OE3 (implementar el flujo completo con web y un solo comando).

## Qué cambia

- `backend/src/req2model/ejecucion/`: ejecuta con pytest las pruebas de una corrida contra una variante del simulador y escribe `resultados/<variante>.json`; genera `informe.json` con el veredicto de cada requisito (`cumple`, `falla`, `sin_prueba`). Orden `python -m req2model.ejecucion <corrida> [--variante correcto|E0N]`.
- API (`/api/corridas…`) para listar corridas, ver su modelo, pruebas y validación, ver su informe y lanzar el flujo sobre una corrida guardada.
- Web: las pantallas "Subir requisitos", "Resultado" e "Informe" con contenido real.
- `docker-compose.yml`: montaje de `schemas/`, `entradas/` y `salidas/` y un servicio `flujo` que, al levantar el sistema, transforma, ejecuta e informa las corridas guardadas sin credenciales.
- CI: la prueba de humo comprueba el flujo de punta a punta sobre una corrida guardada.

## Capacidades

### Capacidades nuevas

- `ejecucion-pruebas`: ejecución de las pruebas de una corrida y registro de resultados.
- `informe-verificacion`: cálculo del veredicto por requisito y de la cobertura.

### Capacidades modificadas

- `interfaz-web`: las tres pantallas muestran datos reales (se añaden requisitos; los actuales no cambian).
- `api-backend`: se añaden las rutas de corridas.
- `despliegue`: el comando único también ejecuta el flujo sobre las salidas guardadas.

## Fuera de alcance

- Generar descripciones con el LLM desde la web cuando hay credenciales (queda como mejora si da tiempo).
- Las métricas de la hipótesis y la comparación con la referencia (cambio `evaluacion`).
- Normalizar requisitos escritos de forma libre.

## Dependencias

- **Contrato (`contrato-descripcion`):** `salidas-guardadas` (estructura, resultados, informe y nombres trazables) y `entrada-requisitos`.
- **Dependencias adicionales, explícitas:**
  - El servicio `flujo` llama a las órdenes `python -m req2model.transformacion` (B) y `python -m req2model.ejecucion` (este cambio) y necesita el servicio `enchufe` (C). Hasta el hito de integración se prueba con corridas de ejemplo hechas a mano que ya incluyen `modelo.sysml` y `pruebas/`.
  - Este cambio y `simulador-enchufe` tocan `docker-compose.yml` y `ci.yml`: se aplica la parte de Compose y CI después de que `simulador-enchufe` esté en `main`.

## Impacto

- **Código:** `backend/src/req2model/ejecucion/`, `backend/src/req2model/api/`, `web/src/`, `docker-compose.yml`, `.github/workflows/ci.yml`.
- **Datos de prueba:** corridas de ejemplo en `backend/tests/datos/salidas/` (no en `salidas/`).
