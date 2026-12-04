# ADR 0001: estructura del repositorio y stack del esqueleto

- **Estado:** aceptado
- **Fecha:** 2026-12-04
- **Cambio OpenSpec:** `esqueleto-del-proyecto`

## Contexto

El repositorio solo tenía documentación. Cuatro personas van a trabajar en paralelo, cada una con un asistente de IA, en las cuatro etapas del flujo (generación, validación, transformación y ejecución), en el simulador del enchufe y en la web. Sin una estructura común, cada cambio inventaría la suya y los componentes no encajarían.

Restricciones:

- Solo la etapa de generación usa IA; las demás son deterministas (ver [`AGENTS.md`](https://github.com/ByGaloZs/req2model-test/blob/main/AGENTS.md)).
- El sistema completo se tiene que levantar con un solo comando y sin credenciales de Copilot.
- El repositorio es público: no puede haber `.env`, claves ni archivos de contraseñas.
- La entrega es el 2026-12-10, así que se prefiere lo simple y conocido.

## Decisión

1. **Monorrepositorio con una carpeta por componente:**

    ```
    backend/      paquete Python req2model (FastAPI y etapas del flujo)
    web/          React con Vite
    broker/       configuración de Mosquitto
    simuladores/  dispositivos simulados
    docs/adr/     decisiones de arquitectura
    docker-compose.yml
    ```

2. **Un subpaquete por etapa** dentro de `backend/src/req2model/`: `generacion` (la única con IA), `validacion`, `transformacion` y `ejecucion`, más `api` para FastAPI. Cada uno declara en su docstring si usa IA. Las etapas se comunican por la descripción JSON, no por red.
3. **Todas las rutas de la API cuelgan de `/api`**, y la web (Vite, tanto en desarrollo como con `vite preview` en el contenedor) reenvía `/api` al backend. El navegador solo habla con la web, no hace falta CORS y el código React no conoce la dirección del backend.
4. **Credenciales del bróker generadas al arrancar.** El `entrypoint` del bróker crea el archivo de contraseñas con `mosquitto_passwd` a partir de `MQTT_USUARIO` y `MQTT_CONTRASENA`. Los valores por defecto son credenciales **de prueba**, solo para el entorno local y el CI, y están en `.env.example`. El bróker no admite conexiones anónimas y aplica una ACL que deniega todo lo que no permite explícitamente; la ACL base solo da acceso a `req2model/#`.
5. **Dependencias fijadas:** imágenes con versión exacta; en Python, dependencias directas exactas en `pyproject.toml` y `requirements.lock` generado con `pip-compile`; en Node, versiones exactas y `package-lock.json` instalado con `npm ci`.
6. **Un solo comando** (`docker compose up --build`) con comprobaciones de salud y `depends_on: service_healthy`, igual en local y en CI. El CI ejecuta además una prueba de humo con pytest contra el sistema levantado.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Un servicio (contenedor) por etapa | Añade red, contratos HTTP y contenedores sin beneficio en un proyecto de este tamaño. |
| nginx para servir la web | Es lo adecuado en producción, pero añade configuración; no hay despliegue en producción en el alcance. Se puede cambiar sin tocar las specs. |
| `uv` o Poetry para Python | Mejores herramientas, pero el equipo ya usa `pip` y `venv`. |
| Subir un archivo `passwd` con hashes de prueba | Un archivo de contraseñas en un repositorio público contradice la regla de no subir credenciales. |
| CORS en el backend en lugar de proxy | Obliga a la web a conocer la URL del backend y a mantener la lista de orígenes. |

## Consecuencias

- Cada cambio posterior sabe dónde escribir: por ejemplo, `validador-json` en `req2model/validacion/` y `simulador-enchufe` en `simuladores/`.
- La separación entre la etapa con IA y las deterministas se ve en el código; revisar que `validacion`, `transformacion` y `ejecucion` no importan nada de `generacion` es sencillo.
- Las credenciales por defecto del bróker son públicas: el bróker solo debe exponerse en la máquina local o en el CI.
- Reorganizar esta estructura exige un ADR nuevo.
