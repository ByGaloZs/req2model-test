# Guía del equipo

Cómo preparar tu entorno y cómo trabajamos en `req2model-test`. Léela antes de empezar a programar.

## 1. Qué necesitas instalado

| Herramienta | Versión | Para qué |
|---|---|---|
| Git | cualquiera reciente | Clonar y versionar |
| Node.js | 20.19 o superior | Instalar OpenSpec y ejecutar las pruebas y la compilación de la web |
| Python | 3.12 | Backend, validador, simuladores, pruebas y documentación |
| Asistente de código | GitHub Copilot (en VS Code) u opencode | Trabajar con OpenSpec |
| Docker y Docker Compose | Docker Compose 2.17 o superior | Levantar el sistema completo con un solo comando |

Comprueba las versiones:

```bash
git --version
node --version
python3 --version
docker --version
docker compose version
```

## 2. Clonar el repositorio

```bash
git clone https://github.com/ByGaloZs/req2model-test.git
cd req2model-test
```

## 3. Instalar OpenSpec

```bash
npm install -g @fission-ai/openspec@latest
openspec --version
```

El repositorio ya está inicializado: **no ejecutes `openspec init`**. La carpeta `openspec/` y las skills de `.agents/skills/` ya están en el repo y las tienes al clonar.

Las skills están preparadas para **GitHub Copilot** y **opencode**. Si usas otro asistente, avisa al equipo antes de añadirlo: `openspec init` crea carpetas propias de cada herramienta dentro del repo.

Comprueba que OpenSpec reconoce el proyecto:

```bash
openspec list
```

## 4. Levantar el sistema completo

Con Docker en marcha, desde la raíz del repositorio:

```bash
docker compose up --build
```

Es el comando único del proyecto: construye y arranca el bróker MQTT, el backend y la web, y espera a que cada servicio esté sano antes de arrancar el siguiente. No necesita credenciales de Copilot ni un archivo `.env`.

| Servicio | Dirección |
|---|---|
| Web | http://localhost:5173 |
| Backend (documentación OpenAPI) | http://localhost:8000/api/docs |
| Bróker MQTT (sin TLS) | `localhost:1883` |

El bróker exige usuario y contraseña. Los valores por defecto son **credenciales de prueba**, públicas y solo para tu máquina y el CI; están en [`.env.example`](.env.example). Si quieres otros, copia ese archivo a `.env` (nunca lo subas). Para parar todo: `docker compose down`.

## 5. Desarrollo y pruebas

### Backend (Python)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # en Windows: .venv\Scripts\activate
pip install -r requirements.lock -e '.[dev]'
pytest                              # pruebas del backend
uvicorn req2model.api:app --reload  # backend en http://localhost:8000
```

Las dependencias directas están fijadas en `pyproject.toml`; `requirements.lock` se genera a partir de él con `pip-compile` (la orden exacta está en la cabecera del archivo). No edites el `.lock` a mano.

### Web (React con Vite)

```bash
cd web
npm ci
npm test         # pruebas con Vitest
npm run dev      # web en http://localhost:5173, reenvía /api al backend en el puerto 8000
npm run build    # compilación de producción
```

Añade dependencias con versión exacta (`npm install --save-exact`).

### Prueba de humo del sistema completo

Con el sistema levantado y el entorno del backend activado:

```bash
docker compose up --build --wait
cd backend && pytest -m humo
```

Comprueba que el backend y la web responden, que la web reenvía `/api` y que el bróker rechaza conexiones sin credenciales o con contraseña incorrecta, acepta las de prueba y deniega lo que no permite su ACL. El CI la ejecuta en cada PR.

### Documentación

```bash
pip install -r requirements-docs.txt
mkdocs serve -a 127.0.0.1:8001     # el puerto 8000 lo usa el backend
```

### Estructura del repositorio

```
backend/      paquete Python req2model: api/ y una carpeta por etapa del flujo
              (generacion: la única con IA; validacion, transformacion, ejecucion: sin IA)
web/          React con Vite: subir requisitos, resultado e informe
broker/       Mosquitto: configuración, plantilla de ACL y entrypoint
simuladores/  dispositivos simulados
docs/         documentación (MkDocs) y decisiones de arquitectura en docs/adr/
openspec/     especificaciones y cambios
```

La justificación está en el [ADR 0001](docs/adr/0001-estructura-del-repositorio.md). Cambiar esta estructura exige un ADR nuevo.

## 6. Qué leer primero

1. [`AGENTS.md`](AGENTS.md): las reglas de arquitectura y de trabajo. Tu asistente de código también lo lee.
2. [`docs/que-vamos-a-hacer.md`](docs/que-vamos-a-hacer.md): la idea en lenguaje sencillo.
3. [`docs/00-planteamiento.md`](docs/00-planteamiento.md): hipótesis, objetivos, estado del arte y propuesta.

## 7. Qué es OpenSpec y para qué lo usamos

OpenSpec sirve para que el equipo y los asistentes de IA **acuerden por escrito qué debe hacer el sistema antes de programarlo**, y para que esa especificación siga siendo cierta cuando el código cambia.

Hay dos carpetas que conviene distinguir:

- **`openspec/specs/`**: cómo se comporta el sistema **hoy**. Es la fuente de verdad.
- **`openspec/changes/<nombre>/`**: un cambio **planificado** que todavía no está terminado.

Nos sirve por dos motivos:

- **Coordinación.** Los cuatro trabajamos en paralelo con asistentes de IA. Si cada cambio se acuerda antes de programarlo, los componentes encajan (por ejemplo, el JSON que produce el generador es el que espera el validador).
- **Trazabilidad para la evaluación.** Cada cambio deja escrito el porqué, el qué, el cómo y los pasos, con su historial en git. El enunciado pide trazabilidad entre requisitos, decisiones, componentes y pruebas.

### El ciclo de un cambio

| Paso | Skill | Qué pasa | Quién decide |
|---|---|---|---|
| **0. Explorar** (opcional) | `openspec-explore` | Pensar una idea con el asistente antes de decidir qué construir. No escribe nada. | — |
| **1. Proponer** | `openspec-propose` | Crea `openspec/changes/<nombre>/` con `proposal.md` (qué y por qué), `specs/<capacidad>/spec.md` (requisitos con escenarios), `design.md` (cómo, opcional) y `tasks.md` (pasos de implementación). | **El equipo revisa el plan antes de programar.** Para corregirlo: `openspec-update-change`. |
| **2. Aplicar** | `openspec-apply-change` | El asistente implementa las tareas de `tasks.md` y las va marcando. | Revisas el código que genera. |
| **3. Archivar** | `openspec-archive-change` | Fusiona las specs del cambio con `openspec/specs/` y mueve el cambio a `openspec/changes/archive/`. | Cuando el cambio está terminado y fusionado en `main`. |

Las skills se usan pidiéndoselo al asistente en lenguaje natural, por ejemplo: *"usa openspec-propose para el simulador del enchufe"*. Si no sabes qué toca, pide *"usa openspec para ver dónde estamos"*: la skill `openspec` revisa el estado y propone el siguiente paso.

Comandos útiles en la terminal:

```bash
openspec list                     # cambios en curso
openspec status --change <nombre> # estado de un cambio
openspec validate                 # comprueba el formato de specs y cambios
```

### Reglas del equipo para OpenSpec

- **Un cambio por funcionalidad.** Por ejemplo: `esqueleto-del-proyecto`, `generador-copilot`, `validador-json`, `transformacion-sysml-pytest`, `simulador-enchufe`, `informe-web`, `evaluacion-hipotesis`. No los hagas demasiado pequeños: cada uno tiene su coste de planificación.
- **Cada propuesta indica a qué objetivo (OE1–OE4) pertenece.** Lo exige `openspec/config.yaml`.
- **La propuesta se revisa antes de aplicar.** Abre la PR con la propuesta y avisa al grupo; no apliques hasta que alguien más la haya leído.
- **Las decisiones de arquitectura llevan un ADR** en `docs/adr/`.
- **Archiva al terminar cada cambio**, no todos al final.

## 8. Flujo de trabajo con Git y GitHub

1. Crea o toma una **issue** y asígnala al milestone de su objetivo (OE1–OE4).
2. Crea una **rama** con el nombre del cambio:
   ```bash
   git checkout main && git pull
   git checkout -b cambio/simulador-enchufe
   ```
3. **Propón** el cambio con OpenSpec, haz commit de la propuesta y abre una PR.
4. Cuando la propuesta esté revisada, **aplica** el cambio en la misma rama.
5. Cuando el código esté revisado y el CI pase, **fusiona** la PR en `main` y **archiva** el cambio.

Convenciones:

- Mensajes de commit en español, con prefijo de tipo: `feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`.
- Los commits van con tu identidad. **No añadas co-autores ni firmas de herramientas de IA** en commits, PRs ni archivos. Si tu asistente las añade (en el mensaje del commit o en la descripción de la PR), bórralas.
- Tu asistente no debe hacer commits ni push salvo que se lo pidas (está indicado en `AGENTS.md`).
- No subas claves, tokens ni archivos `.env`: el repositorio es público.
