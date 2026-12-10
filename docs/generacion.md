# Cómo se generan las corridas

La generación es la única etapa con IA. Lanza el LLM a través del Copilot SDK y guarda cada corrida en `salidas/`. El resto del flujo (validación, transformación, ejecución e informe) no la necesita: trabaja con las corridas guardadas y sin credenciales de Copilot.

Solo hace falta seguir esta página para lanzar corridas nuevas, por ejemplo las de la cerradura o más repeticiones del enchufe. Para levantar el sistema con las corridas que ya están en el repositorio basta con `docker compose up --build`.

El diseño y sus decisiones están en el [`design.md` de `generador-copilot`](https://github.com/ByGaloZs/req2model-test/blob/main/openspec/changes/archive/2026-12-08-generador-copilot/design.md).

## Qué necesitas

- Una cuenta de GitHub con GitHub Copilot.
- El entorno del backend: `python -m venv .venv && .venv/bin/pip install -e .` dentro de `backend/`.
- Un **token fine-grained** de GitHub con el permiso de cuenta **Copilot Requests**.

!!! warning "El token de `gh auth token` no sirve"
    Con un token clásico o el de `gh auth token`, el SDK dice que la sesión es correcta, pero el servicio de Copilot lo rechaza ("Personal Access Tokens are not supported for this endpoint"). El generador lo detecta antes de generar y termina sin crear ninguna corrida.

## 1. Crear y guardar el token

1. Crea el token en [github.com/settings/personal-access-tokens](https://github.com/settings/personal-access-tokens): tipo *fine-grained*, permiso de cuenta *Copilot Requests*, sin permisos de repositorio y con caducidad corta.
2. Guárdalo en un archivo **fuera del repositorio**, legible solo por ti. Esta orden lo pide sin mostrarlo en pantalla:

    ```bash
    mkdir -p ~/.config/req2model && read -rsp "Token: " T && printf 'export COPILOT_GITHUB_TOKEN=%s\n' "$T" > ~/.config/req2model/copilot.env && chmod 600 ~/.config/req2model/copilot.env && unset T
    ```

3. Cárgalo en la terminal donde vayas a generar. `GH_TOKEN` y `GITHUB_TOKEN` tienen menos prioridad que `COPILOT_GITHUB_TOKEN`, pero es mejor quitarlos para no usar uno equivocado:

    ```bash
    source ~/.config/req2model/copilot.env && unset GH_TOKEN GITHUB_TOKEN
    ```

No subas nunca el token ni lo pegues en un chat o en un issue: el repositorio es público. El generador no lo escribe en las corridas.

## 2. Comprobar la cuenta sin gastar peticiones

Desde `backend/`, con el token cargado. Ninguna de las dos órdenes envía mensajes al LLM.

```bash
.venv/bin/python -m req2model.generacion.comprobar_sdk --modelos
```

Lista los modelos de la cuenta, si admiten herramientas y su precio por millón de tokens. El modelo de todas las corridas es **`gpt-6-luna`**; tiene que salir como utilizable.

```bash
.venv/bin/python -m req2model.generacion.comprobar_sdk
```

Comprueba que la rama herramienta solo ofrece `submit_model` al modelo y que la referencia no ofrece ninguna herramienta. Debe terminar con `OK`.

## 3. Lanzar las corridas

Desde `backend/`, con el token cargado:

```bash
.venv/bin/python -m req2model.generacion --dispositivo enchufe --rama herramienta --repeticiones 5
```

```bash
.venv/bin/python -m req2model.generacion --dispositivo enchufe --rama referencia --repeticiones 5
```

| Opción | Qué hace |
|---|---|
| `--dispositivo` | Carpeta de `entradas/` (`requisitos.json` y `contexto.md`) |
| `--rama` | `herramienta` (descripción estructurada, validación y hasta 3 intentos) o `referencia` (IA directa, una sola petición) |
| `--repeticiones` | Corridas que se lanzan, una detrás de otra |
| `--modelo` | Modelo del LLM; por defecto `gpt-6-luna`. No lo cambies en las corridas de la evaluación |
| `--max-intentos` | Intentos de la rama herramienta; por defecto 3 |

Cada corrida de la herramienta tarda alrededor de un minuto. La orden escribe una línea por corrida, por ejemplo `20261207-1748-enchufe-herramienta-1: 1 intento(s) válida`.

La referencia avisa (y lo apunta en `meta.json` como `aviso_modelo`) si su modelo no coincide con el de las corridas de la herramienta del mismo dispositivo.

## 4. Comprobar y ejecutar lo generado

Desde `backend/`, que todas las corridas tengan la estructura de la spec `salidas-guardadas`:

```bash
.venv/bin/python -m pytest tests/test_corridas_guardadas.py -q
```

Para ver el resultado de una corrida contra el simulador correcto, desde la raíz del repositorio, con el bróker y el simulador levantados:

```bash
docker compose up -d --build --wait broker enchufe
```

```bash
backend/.venv/bin/python -m req2model.transformacion <corrida>
```

```bash
backend/.venv/bin/python -m req2model.ejecucion <corrida> --restablecer
```

La transformación solo hace falta en la rama herramienta: en la referencia, el modelo y las pruebas los escribió la IA. `--restablecer` devuelve el simulador del dispositivo de la corrida (el de su `meta.json`) a su estado de arranque antes de cada prueba; sin él, el resultado de una prueba puede depender de la anterior.

Para la cerradura, el simulador se levanta con su perfil: `docker compose --profile evaluacion up -d --build --wait broker cerradura`.

## Qué queda en cada corrida

Una carpeta `salidas/AAAAMMDD-HHMM-<dispositivo>-<rama>-<n>/` con los prompts enviados, las respuestas en bruto, `meta.json` (modelo, versión del SDK, fecha, intentos) y, en la herramienta, `descripcion.json` y `validacion.json`. El detalle está en [`salidas/README.md`](https://github.com/ByGaloZs/req2model-test/blob/main/salidas/README.md).

## Reglas para las corridas de la evaluación

- **El mismo modelo en todas**, de las dos ramas y de los dos dispositivos: `gpt-6-luna`.
- **Los prompts no se tocan** (`backend/src/req2model/generacion/prompts.py`). Si se cambian, hay que repetir todas las corridas, porque todas deben salir de los mismos prompts. Durante la evaluación con la cerradura no se cambian en ningún caso: mediría la generalización con prompts ajustados a ella.
- **No se borran ni se editan corridas** después de ver sus resultados. Una corrida que no llega a ser válida también cuenta.
- Las corridas se suben al repositorio con un PR, como cualquier cambio.

## Demo en vivo desde la web

Para la presentación, la web puede generar corridas del enchufe con el LLM y ejecutarlas, todo desde la pantalla "Subir requisitos" (bloque "Demo en vivo"). Estas corridas se guardan en `demo/`, no en `salidas/`: **no cuentan para la evaluación** y el servicio `flujo` no las ejecuta al arrancar ([ADR 0003](adr/0003-demo-en-vivo.md)).

1. Levanta el sistema con el token en el entorno. Compose solo se lo pasa al backend:

        source ~/.config/req2model/copilot.env && unset GH_TOKEN GITHUB_TOKEN
        docker compose up -d --build

    Sin el token, todo funciona igual, pero los botones "Generar" salen desactivados.

2. En http://localhost:5173, pulsa "Generar con la herramienta" o "Generar con la IA directa". La herramienta tarda alrededor de un minuto por intento, y la IA directa algo menos. Al terminar, la corrida aparece en la tabla como "Sin ejecutar".
3. Pulsa "Ejecutar" para ver la transformación, las pruebas contra el enchufe simulado correcto y el informe. Si lanzas varias, esperan su turno ("En espera"): todas usan el mismo enchufe simulado.
4. Pulsa "Ejecutar con E03" para ejecutar las mismas pruebas contra el enchufe con error de la demo (`E03`: `TOGGLE` siempre enciende, rompe REQ-006). La fila dice si la corrida **lo detecta**: alguna prueba que pasaba con el enchufe correcto falla con el error. Hazlo con una corrida de la herramienta y otra de la IA directa para compararlas. Otro error: `DEMO_ERROR=E05 docker compose up -d --build`.
5. "Ver resultado", "Ver prompts" y "Ver informe". El informe muestra, debajo de los requisitos, la sección "Errores inyectados". En las corridas de `salidas/` tiene los diez errores de la evaluación.

"Reiniciar demo" borra todas las corridas de `demo/`, para ensayar las veces que haga falta.
