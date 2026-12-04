# Diseño: esqueleto del proyecto

## Contexto

El repositorio solo tiene documentación (MkDocs) y un workflow que la publica en GitHub Pages. No hay código. El stack está fijado en `AGENTS.md` (Python 3.12 con FastAPI, React con Vite, Mosquitto, Docker Compose, pytest) y el motivo del cambio está en `proposal.md`. Los requisitos observables están en `specs/`.

Restricciones que condicionan el diseño:

- El repositorio es público: no puede haber `.env`, claves ni archivos de contraseñas.
- Cuatro personas trabajan en paralelo con asistentes de IA: la estructura tiene que dejar claro dónde va cada etapa del flujo para que los cambios no se pisen.
- La entrega es el 2026-12-10: se prefiere lo simple y conocido.

## Objetivos y no objetivos

**Objetivos:**

- Fijar la estructura de carpetas para que cada etapa del flujo tenga su sitio y la separación IA / sin IA se vea en el código.
- Un comando único, igual en local y en CI.
- Dejar el bróker con autenticación y ACL desde el principio, porque los requisitos de seguridad del enchufe (ETSI EN 303 645) dependen de ello.

**No objetivos:**

- Imágenes optimizadas para producción, recarga en caliente dentro de Docker o despliegue en la nube.
- Decidir la estructura interna de cada etapa más allá del nombre de su módulo; eso lo decide el cambio de cada etapa.

## Decisiones

### 1. Monorrepositorio con una carpeta por componente

```
backend/            # paquete Python req2model (FastAPI + etapas del flujo)
  pyproject.toml
  requirements.lock # dependencias fijadas
  Dockerfile
  src/req2model/
    api/            # FastAPI: rutas /api/*
    generacion/     # etapa 1 (única con IA, Copilot SDK) — vacía
    validacion/     # etapa 2 — vacía
    transformacion/ # etapa 3 — vacía
    ejecucion/      # etapa 4 — vacía
  tests/
web/                # React + Vite
broker/             # mosquitto.conf, acl, entrypoint que genera el passwd
simuladores/        # dispositivos simulados (cambio simulador-enchufe)
docker-compose.yml
.env.example
docs/adr/
```

Las cuatro etapas son subpaquetes de un mismo paquete Python, con un `__init__.py` y un docstring que dice si usa IA o no. Así la separación de `AGENTS.md` queda visible y cada cambio posterior sabe dónde escribir.

*Alternativa descartada:* un servicio por etapa. Añade red, contratos HTTP y contenedores sin ganar nada en un proyecto de cuatro personas y una semana; las etapas ya se comunican por la descripción JSON.

### 2. Gestión de dependencias de Python con `pip` y archivo de bloqueo

`pyproject.toml` declara las dependencias directas con versión exacta (`fastapi==…`, `uvicorn==…`) y las de desarrollo como extra `dev` (`pytest`, `httpx`, `paho-mqtt` para la prueba de humo). `requirements.lock` se genera con `pip-compile` (pip-tools) y es lo que instala el Dockerfile y el CI.

*Alternativa descartada:* `uv` o Poetry. Son mejores herramientas, pero el equipo ya usa `pip` y `venv` (ver `CONTRIBUTING.md`) y no merece la pena añadir otra a una semana de la entrega.

### 3. La web reenvía `/api` al backend

Vite (en desarrollo) y el contenedor de la web reenvían las rutas `/api/*` al servicio `backend`. El navegador solo habla con la web, no hace falta CORS y el código React no conoce la dirección del backend. Por eso todas las rutas de la API cuelgan de `/api` (spec `api-backend`).

En el contenedor, la web se sirve con el servidor de vista previa de Vite (`vite preview`) con el proxy configurado, en el puerto 5173.

*Alternativa descartada:* nginx sirviendo la compilación estática. Es lo correcto en producción, pero añade una configuración más que mantener; no hay despliegue en producción en el alcance. Si diera problemas, se cambia sin tocar las specs.

### 4. Credenciales del bróker generadas al arrancar

Mosquitto necesita un archivo de contraseñas con hashes. En lugar de subirlo, el `entrypoint` del servicio `broker` lo genera dentro del contenedor con `mosquitto_passwd -b` a partir de `MQTT_USUARIO` y `MQTT_CONTRASENA`. Como el usuario es configurable, la ACL también se genera al arrancar desde `broker/acl.plantilla`. El servicio usa una imagen propia (`broker/Dockerfile`) sobre `eclipse-mosquitto` con la configuración copiada. `docker-compose.yml` usa `${MQTT_USUARIO:-req2model}` y `${MQTT_CONTRASENA:-…}` con valores de prueba, que también se documentan en `.env.example`. `.gitignore` ya excluye `.env`; se añade el `passwd` generado.

La configuración: `allow_anonymous false`, `listener 1883`, `password_file` y `acl_file`. La ACL base da al usuario de prueba lectura y escritura en `req2model/#` y nada más, suficiente para la prueba de humo del CI. El cambio `simulador-enchufe` añadirá los usuarios y temas del enchufe.

*Alternativa descartada:* subir un `passwd` con hashes de prueba. Funciona, pero un archivo de contraseñas en un repositorio público da mala impresión en una evaluación que pide no subir credenciales.

### 5. Comprobaciones de salud y orden de arranque

- `broker`: `mosquitto_pub` autenticado en `req2model/salud` (un tema que la ACL base permite; leer `$SYS/broker/uptime` exigiría abrir `$SYS` en la ACL).
- `backend`: `GET /api/salud` con Python (la imagen slim no trae `curl`).
- `web`: `GET /` con `wget` (imagen Alpine).
- `depends_on` con `condition: service_healthy`: `backend` espera a `broker` y `web` espera a `backend`.

El backend todavía no se conecta al bróker; la dependencia se declara ya porque la etapa de ejecución lo necesitará.

### 6. Prueba de humo como pytest marcado

La prueba de humo vive en `backend/tests/humo/` y está marcada con `@pytest.mark.humo`, excluida por defecto (`addopts = -m "not humo"`). Comprueba, contra el sistema levantado: salud del backend, que la web responde y reenvía `/api/salud`, que el bróker rechaza una conexión sin credenciales y que acepta la de prueba. Se usa `paho-mqtt` como cliente. El CI hace `docker compose up --build --wait`, ejecuta `pytest -m humo` y, si falla, imprime `docker compose logs`.

*Alternativa descartada:* un script de shell con `curl` y `mosquitto_pub`. Es más corto, pero las pruebas del proyecto ya son pytest y así el equipo tiene un único sitio y lenguaje para las pruebas.

### 7. CI separado del de documentación

Nuevo `.github/workflows/ci.yml` con tres trabajos: `backend` (instala desde `requirements.lock` y ejecuta `pytest`), `web` (`npm ci` y `npm run build`) y `humo` (depende de los dos anteriores). El workflow `docs.yml` no se toca. Las acciones se fijan a la versión mayor, como ya hace `docs.yml`.

### 8. Versión del backend

La versión se lee de los metadatos del paquete (`importlib.metadata.version("req2model")`), que salen de `pyproject.toml`. Empieza en `0.1.0`.

## Riesgos y compromisos

- [Las versiones exactas de imágenes y paquetes se eligen al implementar y pueden tener incompatibilidades] → Se elige la última estable de cada una el día de la implementación y la prueba de humo del CI lo detecta.
- [`vite preview` no está pensado para producción] → Aceptado: no hay despliegue en producción en el alcance; la decisión es reversible sin tocar las specs.
- [`docker compose up --wait` requiere Docker Compose v2.17 o superior] → Se indica la versión mínima en `CONTRIBUTING.md`; los runners de GitHub la cumplen.
- [Las credenciales de prueba por defecto son públicas] → Son solo para el entorno local y el CI, sin TLS ni exposición fuera de la máquina; `.env.example` y el ADR lo dicen explícitamente.
- [Las carpetas vacías de las etapas pueden llevar a que cada cambio las reorganice] → El ADR 0001 fija la estructura; reorganizarla exige un ADR nuevo.

## Plan de migración

No hay nada desplegado ni datos que migrar. Para deshacer el cambio basta con revertir el commit.
