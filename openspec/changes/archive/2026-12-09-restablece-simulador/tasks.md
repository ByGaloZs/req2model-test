# Tareas

## 1. Simulador

- [x] 1.1 Implementar `restablecer` en `sim/enchufe/control` (relé apagado y `TelePeriod` de 10 s contando desde ese momento, sin publicar); verificar con una prueba de la lógica y otra contra el bróker (escenario "Restablecer después de cambiar el estado").

## 2. Ejecución

- [x] 2.1 Añadir al plugin de la ejecución la preparación de cada prueba (esperar `Online`, publicar `restablecer`, confirmar con la consulta de `POWER`), activada con `--restablecer` en `python -m req2model.ejecucion` o con `REQ2MODEL_RESTABLECER=1` (lo pone `docker-compose.yml`); verificar con pruebas sin red (`backend/tests/test_restablecer.py`) que la opción se pasa y que un fallo al restablecer cuenta como `error`.
- [x] 2.2 Volver a ejecutar las corridas del enchufe guardadas; verificar que REQ-011 de `20261207-1718-enchufe-herramienta-1` pasa con el simulador correcto (comprobado en local con las corridas del PR #31: 15 pruebas pasan y REQ-011 sale *cumple*).
- [x] 2.3 Confirmar el restablecimiento con la consulta de `TelePeriod` en lugar de la de `POWER`, que E06 convierte en `TOGGLE`; verificar con una prueba sin red de `Restablecedor` ante un simulador con E06 y con una prueba del simulador que restablece con cada error inyectado.

- [x] 2.4 Restablecer el simulador del dispositivo de cada corrida (`meta.json`), con el banco de pruebas de la cerradura (`online` en `cerradura/availability`, dos `restablecer` en `sim/cerradura/control` y dos `LOCKED` en `cerradura/state`); verificar con pruebas sin red de `Restablecedor` (cerradura, estado atrasado, sin confirmación, dispositivo desconocido) y contra el bróker con las corridas de la cerradura y cada error E01–E06, sin ningún `error` (comprobado en local en una copia: con el simulador correcto el restablecimiento evita 5 fallos que dependían del orden; las corridas del enchufe dan lo mismo que antes).

## Seguimiento del flujo

- Archivar después de `informe-web` y `simulador-enchufe`, con `main` actualizado.
