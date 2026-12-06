# Errores inyectados del enchufe

Se activan con `ENCHUFE_ERRORES`, una lista separada por comas (`ENCHUFE_ERRORES=E01` o `E01,E03`). Sin la variable, el simulador es el correcto. Un identificador desconocido hace que el simulador no arranque.

Cada error cambia **solo** el comportamiento descrito; el resto es el del simulador correcto (spec `simulador-enchufe`). Estos identificadores no aparecen en `entradas/` ni en nada de lo que recibe la IA.

| Id | Requisito que incumple | Comportamiento erróneo |
|---|---|---|
| `E01` | REQ-001 (confirmar `POWER` en menos de 1 s) | Tras una orden de potencia válida (`ON`, `OFF`, `TOGGLE`, `1`, `0`, `2`), `stat/enchufe/RESULT` y `stat/enchufe/POWER` llegan 2 segundos tarde. La consulta vacía y las órdenes desconocidas no cambian. |

Faltan entre 4 y 9 errores más (tarea 4.1 de `simulador-enchufe`).
