# Tareas

## 1. Datos de ejemplo

- [x] 1.1 Crear el **doble** del resto del flujo: dos corridas de ejemplo hechas a mano en `backend/tests/datos/salidas/` (una de la herramienta con 2 intentos y otra de la referencia), con `meta.json`, `validacion.json`, `modelo.sysml` y `pruebas/test_enchufe.py` autosuficientes (una prueba que pasa, una que falla, sin bróker); verificar con una prueba que comprueba su estructura contra `salidas-guardadas`.

## 2. Ejecución e informe

- [x] 2.1 Implementar `python -m req2model.ejecucion` (pytest con un plugin que lee `verifica` y escribe `resultados/<variante>.json`, incluido el caso de pruebas que no cargan); verificar con pytest sobre las corridas de ejemplo.
- [x] 2.2 Implementar el cálculo de `informe.json` (veredictos y cobertura); verificar con pytest los escenarios de `informe-verificacion`.

## 3. API y web

- [x] 3.1 Añadir las rutas `/api/corridas…` con la raíz de datos configurable (`REQ2MODEL_RAIZ`); verificar con `TestClient` sobre las corridas de ejemplo (lista, detalle, informe, 404 y ejecución en segundo plano).
- [ ] 3.2 Implementar las pantallas "Subir requisitos", "Resultado" e "Informe"; verificar con Vitest y Testing Library con `fetch` simulado que devuelve las corridas de ejemplo, y `npm run build`.

## 4. Comando único y CI

- [ ] 4.1 Tras archivar `simulador-enchufe`: montar `schemas/`, `entradas/` y `salidas/` en `docker-compose.yml` y añadir el servicio `flujo` (variante `correcto`); verificar con `docker compose up --build --wait` sobre una corrida de ejemplo copiada a `salidas/`.
- [ ] 4.2 Ampliar la prueba de humo: existe `informe.json` de la corrida y `GET /api/corridas/{corrida}/informe` responde 200; verificar con `pytest -m humo` en local y en el CI de la PR.

## Seguimiento del flujo

- Archivar después de `generador-copilot`, con `main` actualizado; es el último cambio de OE3.
