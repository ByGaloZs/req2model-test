# Propuesta: validador y transformación

**Responsable:** B, Gustavo Lucca.

## Por qué

Las etapas 2 y 3 son las que hacen que el enfoque sea verificable: la validación (sin IA) decide si la descripción de la IA es correcta y completa y le devuelve los errores, y la transformación (sin IA) genera con plantillas fijas el modelo SysML v2 y las pruebas pytest desde la misma descripción, de modo que la trazabilidad es real.

**Objetivo específico:** OE3 (implementar el flujo). Las plantillas y el mapeo de pasos completan el diseño de OE2.

## Qué cambia

- `backend/src/req2model/validacion/`: validación con `schemas/descripcion.schema.json` y las reglas de coherencia del contrato; devuelve la lista de errores del contrato. Orden `python -m req2model.validacion <descripcion.json>`.
- `backend/src/req2model/transformacion/`:
  - Plantillas fijas (Jinja2) del modelo SysML v2 (`part def`, `requirement def`, `verification def` con `verify`) y de las pruebas pytest, una plantilla por tipo de paso.
  - La biblioteca de pasos MQTT que usan las pruebas generadas (publicar, esperar con plazo, comparar contenido, periodicidad, última voluntad, conexión sin credenciales, publicación no permitida).
  - Comprobación secundaria del modelo con sysmlpy.
  - Orden `python -m req2model.transformacion <corrida>` que escribe `modelo.sysml` y `pruebas/` en la corrida.

## Capacidades

### Capacidades nuevas

- `validacion-descripcion`: validación determinista de la descripción y salida de errores.
- `transformacion-modelo-pruebas`: generación del modelo SysML v2 y de las pruebas pytest con plantillas fijas.

### Capacidades modificadas

Ninguna.

## Fuera de alcance

- Llamar al LLM o al bucle de corrección (es del generador).
- Ejecutar las pruebas contra el simulador y decidir veredictos (es de `informe-web`).
- Ampliar el vocabulario de pasos: exige una versión nueva del contrato.
- Validar o transformar las salidas de la referencia de IA directa.

## Dependencias

- **Contrato (`contrato-descripcion`):** el schema, las reglas de coherencia, el formato de errores, `ejemplos/enchufe.descripcion.json`, los nombres trazables de `salidas-guardadas` y la conexión de las pruebas de `contrato-enchufe` (`MQTT_HOST`, usuario `pruebas`, tema de control).
- No hay dependencias de código con otros cambios: se trabaja contra el ejemplo a mano y un bróker MQTT en memoria.

## Impacto

- **Código:** `backend/src/req2model/validacion/`, `backend/src/req2model/transformacion/` y sus pruebas.
- **Dependencias:** `jinja2`, `paho-mqtt` (pasa de `dev` a dependencia principal, porque lo usan las pruebas generadas) y `sysmlpy`, con versión exacta; regeneración de `requirements.lock`.
