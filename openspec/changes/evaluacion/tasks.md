# Tareas

## 1. Cálculo de métricas (B, Gustavo Lucca; desde que esté archivado `validador-y-transformacion`)

- [ ] 1.1 Crear el **doble** de datos: corridas sintéticas en `backend/tests/datos/evaluacion/` (dos por rama, con `resultados/` de varias variantes y revisiones CSV) con los valores esperados calculados a mano; verificar con una prueba de estructura.
- [ ] 1.2 Implementar la detección de errores, la cobertura, la validez y la expresabilidad; verificar con pytest contra los valores calculados a mano, incluido el caso de la prueba que ya fallaba.
- [ ] 1.3 Implementar la métrica de los revisores y su acuerdo, con la plantilla `evaluacion/revisiones/plantilla.csv`; verificar con pytest el caso de desacuerdo.
- [ ] 1.4 Implementar la media, la desviación típica, la decisión de la hipótesis y la generación de `evaluacion/resultados.json` y `docs/resultados.md` (en `nav` de `mkdocs.yml`); verificar con pytest los dos casos de decisión, la reproducibilidad y `mkdocs build --strict`.

## 2. Ejecución de la evaluación (D, Matteo Davidhi)

- [ ] 2.1 Implementar `python -m req2model.evaluacion ejecutar`, que recorre las corridas y las variantes reiniciando `enchufe` con `docker compose`; verificar con una prueba que usa un ejecutor de órdenes falso y comprueba la secuencia de reinicios y ejecuciones.
- [ ] 2.2 Con las corridas reales de A y los errores de C, ejecutar la evaluación completa del enchufe, recoger las revisiones de Gustavo Lucca y Javier Lopez y generar `docs/resultados.md`; verificar que el informe acepta o rechaza la hipótesis con media y variación de ambas ramas.

## Seguimiento del flujo

- Archivar el último, con `main` actualizado y los resultados finales en el repositorio.
