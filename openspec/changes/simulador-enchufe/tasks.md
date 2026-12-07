# Tareas

## 1. Requisitos del enchufe

- [x] 1.1 Ampliar `entradas/enchufe/requisitos.json` a 18–22 requisitos con `tipo` y `fuente` (Tasmota MQTT y Commands; ETSI EN 303 645 cláusulas 5.1, 5.3, 5.5, 5.6) y completar `contexto.md`; verificar con la prueba de formato de entradas del contrato.

## 2. Bróker

- [x] 2.1 Añadir los usuarios `enchufe` y `pruebas` al `entrypoint` y a `acl.plantilla`, y `MQTT_ENCHUFE_CONTRASENA` y `MQTT_PRUEBAS_CONTRASENA` a `docker-compose.yml` y `.env.example`; verificar ampliando `backend/tests/humo/` con: `pruebas` publica en `cmnd/enchufe/POWER`, y `pruebas` no puede publicar en `stat/enchufe/POWER`.

## 3. Simulador

- [x] 3.1 Implementar en `simuladores/enchufe/` POWER (todas las cargas del contrato), RESULT, la consulta vacía y la LWT; verificar con pytest contra el bróker del Compose usando como **doble** de las pruebas generadas un cliente paho escrito a mano con el usuario `pruebas`.
- [ ] 3.2 Implementar TelePeriod y `tele/enchufe/STATE`, y el control `sim/enchufe/control`; verificar con pytest (periodo de 10 s y cambio a otro valor; `Offline` y luego `Online` tras `desconectar`).
- [x] 3.3 Añadir el Dockerfile (imagen base con versión exacta), el servicio `enchufe` con comprobación de salud y el trabajo `simuladores` en `.github/workflows/ci.yml`; verificar con `docker compose up --build --wait` y con el CI de la PR.

## 4. Errores inyectados

- [ ] 4.1 Implementar entre 5 y 10 errores activables con `ENCHUFE_ERRORES` y documentarlos en `simuladores/enchufe/errores.md` (id, requisito que incumple, comportamiento); verificar con una prueba por error que muestra el fallo y que el resto del comportamiento no cambia.

## Seguimiento del flujo

- Archivar después de `validador-y-transformacion`, con `main` actualizado.
- Avisar a `informe-web` cuando esté en `main`, para que haga rebase antes de tocar `docker-compose.yml` y el CI.
