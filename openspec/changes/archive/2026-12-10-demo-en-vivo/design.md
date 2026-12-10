# Diseño: demo en vivo desde la web

## Separación entre IA y el resto

La generación sigue siendo la única etapa con IA y usa el mismo código que la orden `python -m req2model.generacion` (`generar_herramienta`, `generar_referencia`, `guardar`), con el mismo modelo por defecto (`gpt-6-luna`) y el mismo SDK. La API solo la lanza en segundo plano y escribe la corrida en `demo/`. La validación, la transformación, la ejecución y el informe no cambian: la corrida de la demo pasa por el mismo `flujo()` que las de `salidas/`, y el veredicto lo da la ejecución contra el simulador.

## Identificación de las corridas de la demo

El nombre de una corrida no dice si es de la demo o de `salidas/`. En la API, una corrida de la demo se identifica como `demo-<corrida>`; `carpeta_de` resuelve ese prefijo a `<raiz>/demo/<corrida>/` y el resto de nombres a `<raiz>/salidas/`. `listar()` solo devuelve las de `salidas/`, así que el servicio `flujo` (`--pendientes`) y la evaluación (`corridas_de`) no ven la demo sin tocar su código. La transformación recibe la ruta de la carpeta cuando la corrida no está en `salidas/`.

## Generación

- Disponible si el backend tiene `COPILOT_GITHUB_TOKEN`, `GH_TOKEN` o `GITHUB_TOKEN`. Sin token, `GET /api/demo` lo dice y la web desactiva "Generar"; el resto funciona igual.
- Una generación por dispositivo y rama a la vez (409 si ya hay una). El estado vive en memoria, como el de los flujos.
- El número de repetición es el primero libre en `demo/` para ese minuto, para que dos generaciones seguidas no choquen.
- La referencia avisa (`aviso_modelo`) si su modelo no coincide con el de las corridas de la herramienta de `salidas/`, igual que la orden.

## Reiniciar

`POST /api/demo/reiniciar` borra todas las corridas de `demo/` con lo que dejó su ejecución. Solo actúa dentro de `demo/` y responde 409 si hay una generación o una ejecución de la demo en curso.
