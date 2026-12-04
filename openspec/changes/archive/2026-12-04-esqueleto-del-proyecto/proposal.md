# Propuesta: esqueleto del proyecto

## Por qué

El repositorio solo contiene documentación. Los cuatro miembros del equipo van a trabajar en paralelo (generador, validador, transformación, simulador, web) y necesitan antes una estructura común: dónde va cada componente, cómo se levanta todo con un solo comando y qué comprueba el CI. Sin ese esqueleto, cada cambio posterior inventaría su propia organización y los componentes no encajarían. Con la entrega el 2026-12-10, este es el primer cambio que desbloquea a los demás.

**Objetivo específico:** OE3 (implementar el flujo completo con un solo comando y CI que pase). También aporta a OE2, porque fija mediante un ADR la estructura del repositorio y la separación entre componentes.

## Qué cambia

- Estructura de carpetas del monorrepositorio: `backend/` (Python 3.12, FastAPI), `web/` (React con Vite), `broker/` (configuración de Mosquitto), `simuladores/` (vacía, la llena el cambio `simulador-enchufe`) y `docs/adr/`.
- Backend FastAPI mínimo con un endpoint de salud y la documentación OpenAPI automática. Paquete Python con las dependencias fijadas y pruebas con pytest.
- Web React mínima con las tres pantallas del flujo (subir requisitos, resultado, informe) como páginas vacías navegables, que muestra si el backend responde.
- Bróker Mosquitto con usuario, contraseña y ACL, sin TLS. Las credenciales son de prueba, se pasan por variables de entorno con valores por defecto documentados en `.env.example` y no se sube ningún `.env`.
- `docker-compose.yml` con los servicios `web`, `backend` y `broker`, imágenes con versión fijada, y un solo comando (`docker compose up --build`) para levantar el sistema.
- Workflow de CI en GitHub Actions: pruebas del backend, compilación de la web y una prueba de humo que levanta el Compose y comprueba la salud del backend y la autenticación del bróker. El workflow de documentación existente no cambia.
- ADR `docs/adr/0001-estructura-del-repositorio.md` con la estructura y el stack, y actualización de `CONTRIBUTING.md` y `README.md` con el comando único.

## Capacidades

### Capacidades nuevas

- `despliegue`: levantar el sistema completo (web, backend y bróker) con un solo comando y versiones fijadas, sin credenciales de Copilot.
- `broker-mqtt`: bróker MQTT del entorno con autenticación por usuario y contraseña y control de acceso por temas (ACL), sin TLS.
- `api-backend`: API HTTP del backend; en este cambio, la comprobación de salud y la documentación OpenAPI.
- `interfaz-web`: aplicación web con las tres pantallas del flujo; en este cambio, solo la navegación y el estado del backend.
- `integracion-continua`: comprobaciones automáticas que se ejecutan en cada push y PR.

### Capacidades modificadas

Ninguna (no hay especificaciones previas).

## Fuera de alcance

- Cualquier lógica del flujo: generación con el Copilot SDK, validación del JSON, transformación a SysML v2 y pytest, ejecución e informe. Cada una tiene su propio cambio.
- El simulador del enchufe y sus usuarios y reglas de ACL concretas (cambio `simulador-enchufe`). Aquí solo se deja la ACL base y un usuario de prueba.
- La cerradura: no se usa durante el desarrollo.
- TLS, despliegue en la nube, autenticación de usuarios en la web y diseño visual de las pantallas.

## Impacto

- **Código nuevo:** `backend/`, `web/`, `broker/`, `simuladores/`, `docker-compose.yml`, `.env.example`, `.github/workflows/ci.yml`.
- **Documentación:** nuevo `docs/adr/0001-estructura-del-repositorio.md` (y su entrada en `mkdocs.yml`), actualización de `CONTRIBUTING.md` y `README.md`.
- **Dependencias:** FastAPI, Uvicorn, pytest y httpx en Python; React, React Router y Vite en Node; imágenes `python:3.12-slim`, `node` (LTS) y `eclipse-mosquitto:2`, todas con versión exacta.
- **Arquitectura:** sí la afecta; se documenta en el ADR 0001.
