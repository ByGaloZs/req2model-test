# req2model-test

Herramienta web que genera, a partir de los requisitos de un dispositivo IoT que se comunica por MQTT, un modelo SysML v2 y pruebas ejecutables con trazabilidad requisito-modelo-prueba.

Proyecto final de Digitalización de Ingeniería de Sistemas Complejos (Máster en Ciencia y Tecnología Informática, UC3M), Tema 5: generación automática de modelos y pruebas desde requisitos.

**Planteamiento del problema:** https://bygalozs.github.io/req2model-test/00-planteamiento/

## Hipótesis

Si el modelo SysML v2 y las pruebas se generan a partir de una descripción estructurada intermedia, producida por IA y validada y transformada sin IA, entonces el porcentaje de requisitos verificados por una prueba correcta y el porcentaje de errores inyectados detectados son al menos 15 puntos porcentuales mayores, respecto a usar la misma IA directamente con un prompt simple para los mismos requisitos.

## Objetivo general

Desarrollar una herramienta web que, a partir de requisitos de dispositivos IoT sobre MQTT, genere con IA una descripción estructurada validada sin IA y derive de ella un modelo SysML v2 y pruebas ejecutables trazadas, para garantizar el enlace formal entre requisito, modelo y prueba que hoy se pierde al hacerlo a mano o con IA directa.

## Para el equipo

- [`CONTRIBUTING.md`](CONTRIBUTING.md): cómo clonar el repositorio, instalar los requisitos (incluido OpenSpec), qué es OpenSpec y cómo lo usamos, y el flujo de trabajo con Git.
- [`AGENTS.md`](AGENTS.md): reglas de arquitectura y de trabajo para los asistentes de código.

## Documentación en local

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-docs.txt
mkdocs serve
```
