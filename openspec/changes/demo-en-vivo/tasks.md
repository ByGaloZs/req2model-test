# Tareas

## 1. Datos

- [x] 1.1 Crear `demo/` con su `README.md` e ignorar en git lo que genera la demo.

## 2. Backend

- [x] 2.1 `carpeta_de` con el prefijo `demo-`, `listar_demo` y la transformación con ruta para corridas fuera de `salidas/`; verificar con pytest que `listar` y `pendientes` no incluyen la demo.
- [x] 2.2 Rutas `/api/demo`, `/api/demo/generar…` y `/api/demo/reiniciar`, con la generación en segundo plano sobre `demo/`; verificar con `TestClient` y `ClienteLLMFalso` (disponibilidad sin token, generación en `demo/` y no en `salidas/`, 409, 503 sin token, 404 de dispositivo, reiniciar).

## 3. Web y despliegue

- [x] 3.1 Bloque "Demo" en "Subir requisitos"; verificar con Vitest y `npm run build`.
- [x] 3.2 `docker-compose.yml`: `COPILOT_GITHUB_TOKEN` opcional en el backend y montaje de `demo/`; verificar que el sistema arranca sin token y que con token se genera una corrida real en `demo/`.
- [x] 3.3 Documentar la demo en `docs/generacion.md`.
