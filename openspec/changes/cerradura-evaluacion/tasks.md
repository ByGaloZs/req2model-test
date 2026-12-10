# Tareas

## 1. Requisitos y simulador (C, Javier Lopez; desde el lunes 8)

- [x] 1.1 Escribir `entradas/cerradura/requisitos.json` (8–12 requisitos con `tipo` y `fuente`) y `contexto.md` a partir de la documentación MQTT Lock de Home Assistant y ETSI EN 303 645; verificar con la prueba de formato de entradas.
- [x] 1.2 Añadir el usuario `cerradura` y los permisos de `pruebas` sobre sus temas al bróker; verificar con una prueba de humo con perfil `evaluacion`.
- [x] 1.3 Implementar `simuladores/cerradura/` con su Dockerfile y el servicio `cerradura` en el perfil `evaluacion`; verificar con pytest contra el bróker usando como **doble** de las pruebas generadas un cliente paho escrito a mano, y que `docker compose up --build` sin perfil no lo arranca.
- [x] 1.4 Implementar entre 3 y 6 errores con `CERRADURA_ERRORES` y documentarlos en `simuladores/cerradura/errores.md`; verificar con una prueba por error.

## 2. Corridas (A, Mario Padilla)

- [x] 2.1 Lanzar las repeticiones de ambas ramas para la cerradura con el mismo modelo que en el enchufe y guardarlas en `salidas/`; verificar que pasan la prueba de estructura de corridas y que `meta.json` tiene el mismo `llm.modelo`.

## 3. Métricas de generalización (B, Gustavo Lucca, y D, Matteo Davidhi)

- [x] 3.1 Parametrizar por dispositivo `python -m req2model.evaluacion ejecutar` (Matteo) y `calcular` (Gustavo) y variable de errores; verificar con pytest que el enchufe da los mismos resultados que antes y que la cerradura usa `CERRADURA_ERRORES` con el ejecutor de órdenes falso.
- [x] 3.2 Ejecutar la evaluación de la cerradura (Matteo), recoger las revisiones de Gustavo y Javier y añadir (Gustavo) la comparación con el enchufe a `docs/resultados.md`; verificar que la decisión de la hipótesis no cambia y que el informe incluye ambas columnas.

## Seguimiento del flujo

- Archivar después de `evaluacion`, con `main` actualizado; es el último cambio.
