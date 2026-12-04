# Tareas

## 1. Decisión de arquitectura

- [x] 1.1 Escribir `docs/adr/0001-estructura-del-repositorio.md` (contexto, decisión, alternativas y consecuencias: monorrepositorio, una carpeta por componente, un subpaquete por etapa con la separación IA / sin IA, proxy `/api`, credenciales del bróker generadas al arrancar) y añadirlo a `nav` en `mkdocs.yml`; verificar con `mkdocs build --strict`.

## 2. Backend

- [x] 2.1 Crear `backend/pyproject.toml` (paquete `req2model`, versión `0.1.0`, Python 3.12, dependencias directas con versión exacta y extra `dev` con pytest, httpx y paho-mqtt; marcador `humo` registrado y `addopts = -m "not humo"`) y generar `backend/requirements.lock` con `pip-compile`; verificar que `pip install -r requirements.lock -e .[dev]` funciona en un venv limpio.
- [x] 2.2 Crear `src/req2model/` con los subpaquetes `api`, `generacion`, `validacion`, `transformacion` y `ejecucion`, cada uno con un docstring que indique la etapa y si usa IA; verificar que `python -c "import req2model.generacion, req2model.validacion, req2model.transformacion, req2model.ejecucion"` funciona.
- [x] 2.3 Implementar la aplicación FastAPI con `GET /api/salud` (`estado` y `version` desde los metadatos del paquete) y OpenAPI en `/api/openapi.json` y `/api/docs`; verificar con pruebas pytest con `TestClient` que cubren los escenarios de la spec `api-backend` (salud 200, OpenAPI incluye `/api/salud`, `/salud` da 404, arranque sin variables de GitHub).
- [x] 2.4 Crear `backend/Dockerfile` sobre `python:3.12-slim` con versión exacta, que instala desde `requirements.lock` y arranca Uvicorn en el puerto 8000; verificar con `docker build` y `curl http://localhost:8000/api/salud` sobre el contenedor.

## 3. Bróker MQTT

- [x] 3.1 Crear `broker/mosquitto.conf` (`listener 1883`, `allow_anonymous false`, `password_file`, `acl_file`) y `broker/acl.plantilla` con el usuario de prueba limitado a `req2model/#`; verificar revisando que no hay reglas `topic` fuera de usuario ni permisos anónimos.
- [x] 3.2 Crear el `entrypoint` del bróker que genera el archivo de contraseñas con `mosquitto_passwd -b` desde `MQTT_USUARIO` y `MQTT_CONTRASENA` y luego arranca Mosquitto; añadir el `passwd` generado a `.gitignore`; verificar arrancando el contenedor y conectando con `mosquitto_sub` con y sin credenciales.

## 4. Web

- [x] 4.1 Crear `web/` con Vite, React y React Router (versiones exactas y `package-lock.json`), con las pantallas "Subir requisitos" (`/`), "Resultado" (`/resultado`) e "Informe" (`/informe`) y una navegación común; verificar con `npm run build` y abriendo cada ruta directamente en `npm run preview`.
- [x] 4.2 Configurar el proxy de `/api` en `vite.config` (servidor de desarrollo y `preview`, destino configurable por variable de entorno) y el indicador de estado del backend ("Backend: conectado" con la versión, o "Backend: sin conexión"); verificar con una prueba con Vitest y Testing Library que cubre los dos casos de la spec `interfaz-web` con `fetch` simulado, ejecutada con `npm test`.
- [x] 4.3 Crear `web/Dockerfile` sobre `node` LTS Alpine con versión exacta, que instala con `npm ci`, compila y sirve con `vite preview` en el puerto 5173; verificar con `docker build`.

## 5. Docker Compose

- [x] 5.1 Crear `docker-compose.yml` con `broker`, `backend` y `web`, imágenes con versión exacta, puertos 1883, 8000 y 5173, variables `${MQTT_USUARIO:-…}` / `${MQTT_CONTRASENA:-…}`, comprobaciones de salud y `depends_on` con `service_healthy`; crear `.env.example` con los valores de prueba y la advertencia de que son solo para local; verificar con `docker compose up --build --wait` sin `.env` y abriendo `http://localhost:5173`.
- [x] 5.2 Crear la carpeta `simuladores/` con un `README.md` que explique qué irá ahí y en qué cambio; verificar que aparece en el árbol del repositorio.
- [x] 5.3 Escribir la prueba de humo en `backend/tests/humo/` (marcada `humo`): salud del backend, la web responde y reenvía `/api/salud`, el bróker rechaza la conexión sin credenciales y con contraseña incorrecta, acepta la de prueba y no entrega una publicación fuera de la ACL; verificar con `docker compose up --build --wait` y `pytest -m humo` en local.

## 6. Integración continua

- [ ] 6.1 Crear `.github/workflows/ci.yml` (push a `main` y pull requests contra `main`) con los trabajos `backend` (pytest), `web` (`npm ci`, `npm test`, `npm run build`) y `humo` (`docker compose up --build --wait`, `pytest -m humo`, `docker compose logs` si falla, `docker compose down` siempre), sin secretos; verificar que el CI pasa en la pull request de este cambio.
- [ ] 6.2 Comprobar que el CI detecta fallos: en una rama temporal, romper una prueba del backend y poner `allow_anonymous true` en el bróker; verificar que el CI falla en ambos casos y descartar la rama.

## 7. Documentación del equipo

- [x] 7.1 Actualizar `CONTRIBUTING.md` (requisitos con Docker Compose ≥ 2.17, dependencias del backend y de la web, comando único `docker compose up --build`, cómo ejecutar las pruebas y la prueba de humo, estructura de carpetas con enlace al ADR 0001) y `README.md` (comando único y URLs); verificar siguiendo la guía desde un clon limpio.

## Seguimiento del flujo

- Abrir la PR con esta propuesta y esperar la revisión de otro miembro del equipo antes de aplicar.
- Archivar el cambio cuando la PR esté fusionada en `main` y el CI pase.
