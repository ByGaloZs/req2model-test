# Propuesta: demo en vivo desde la web

**Responsable:** A, Mario Padilla. **Revisan:** D (Matteo Davidhi, API y web) y los cuatro, porque añade una carpeta de datos junto a `salidas/` (ver [ADR 0003](../../../docs/adr/0003-demo-en-vivo.md)).

## Por qué

En la presentación hay que enseñar el sistema completo: que la IA genere la descripción, que la validación la corrija, que la transformación produzca el modelo SysML v2 y las pruebas, y que la ejecución contra el simulador dé el veredicto. Hoy la generación solo se lanza desde la terminal y todas las corridas de la web ya están ejecutadas, así que la web no muestra el flujo desde el principio.

Además, una corrida generada para la demo no puede mezclarse con las de la evaluación: las métricas de `docs/resultados.md` salen de todas las corridas de `salidas/`, y el servicio `flujo` ejecuta al arrancar las que no tienen informe.

**Objetivo específico:** OE3 (flujo completo con web y un solo comando). Apoya la demostración de OE4 sin cambiar sus datos.

## Qué cambia

- Carpeta nueva `demo/` en la raíz, con la misma estructura de corrida que `salidas/`. Ni la evaluación ni el servicio `flujo` la leen.
- API: `GET /api/demo` (corridas de la demo y si se puede generar), `POST /api/demo/generar` y `GET /api/demo/generar/{dispositivo}/{rama}` (generación con Copilot en segundo plano, escrita en `demo/`), `POST /api/demo/reiniciar` (deja la demo como al principio). Las corridas de la demo se identifican con el prefijo `demo-` en las rutas `/api/corridas/{corrida}…`, que ya sirven para verlas y ejecutarlas.
- Web: bloque "Demo" al principio de "Subir requisitos", con "Generar" para la herramienta y la referencia, el tiempo de generación en vivo, las corridas de la demo con "Ejecutar" y "Reiniciar demo".
- `docker-compose.yml`: el backend recibe `COPILOT_GITHUB_TOKEN` si está en el entorno al levantar el sistema (opcional), monta `demo/` y usa la hora de Madrid (`TZ`), para que el nombre de las corridas generadas coincida con la hora local.

## Capacidades

### Capacidades modificadas

- `api-backend`: rutas de la demo.
- `interfaz-web`: bloque "Demo" en "Subir requisitos".
- `despliegue`: token opcional para generar en la demo; el arranque sigue sin necesitar credenciales.
- `salidas-guardadas`: la carpeta `demo/` y su exclusión de la evaluación.

## Fuera de alcance

- Generar desde la web corridas de la evaluación (en `salidas/`): siguen generándose con la orden `python -m req2model.generacion`.
- Mostrar en la web los prompts y las respuestas del LLM.
- Publicar el sistema en internet: la demo se hace en local (el bróker no usa TLS).

## Dependencias

- `generador-copilot` (archivado): se reutilizan `generar_herramienta`, `generar_referencia` y `guardar`.
- `informe-web` (archivado): rutas `/api/corridas…` y el flujo de ejecución.

## Impacto

- **Código:** `backend/src/req2model/api/`, `backend/src/req2model/ejecucion/corridas.py` y `flujo.py`, `web/src/`, `docker-compose.yml`, `.gitignore`.
- **Datos:** `demo/` (solo su `README.md` en el repositorio). `salidas/` no cambia.
- **Arquitectura:** [ADR 0003](../../../docs/adr/0003-demo-en-vivo.md).
