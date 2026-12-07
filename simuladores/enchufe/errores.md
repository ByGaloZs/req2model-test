# Errores inyectados del enchufe

Se activan con `ENCHUFE_ERRORES`, una lista separada por comas (`ENCHUFE_ERRORES=E01` o `E01,E03`). Sin la variable, el simulador es el correcto. Un identificador desconocido hace que el simulador no arranque.

Cada error cambia **solo** el comportamiento descrito; el resto es el del simulador correcto (spec `simulador-enchufe`). Estos identificadores no aparecen en `entradas/` ni en nada de lo que recibe la IA. Cada uno incumple un requisito distinto de `entradas/enchufe/requisitos.json`, y entre todos cubren los tipos de paso del vocabulario de pruebas (plazo, contenido, ausencia de mensaje, estado previo, retención, periodicidad y last will).

| Id | Requisito que incumple | Comportamiento erróneo |
|---|---|---|
| `E01` | REQ-001 (confirmar `POWER` en menos de 1 s) | Tras una orden de potencia válida (`ON`, `OFF`, `TOGGLE`, `1`, `0`, `2`), `stat/enchufe/RESULT` y `stat/enchufe/POWER` llegan 2 segundos tarde. La consulta vacía y las órdenes desconocidas no cambian. |
| `E02` | REQ-005 (apagar con `OFF`) | La orden `OFF` no cambia el relé: confirma el estado que tenía (`ON` si estaba encendido). La carga `0` sigue apagando. |
| `E03` | REQ-006 (`TOGGLE` conmuta) | `TOGGLE` y `2` siempre encienden: desde `OFF` funcionan bien, pero desde `ON` confirman `ON` en lugar de apagar. |
| `E04` | REQ-007 (`1` y `0` equivalen a `ON` y `OFF`) | Las cargas `1` y `0` se tratan como órdenes desconocidas: no cambian el estado ni publican nada. `ON`, `OFF`, `TOGGLE` y `2` no cambian. |
| `E05` | REQ-008 (`RESULT` con el campo `POWER`) | Tras las órdenes de potencia y la consulta no se publica `stat/enchufe/RESULT`; `stat/enchufe/POWER` sí. La confirmación de `TelePeriod` en `RESULT` no cambia. |
| `E06` | REQ-009 (la consulta vacía no cambia el estado) | La carga vacía en `cmnd/enchufe/POWER` conmuta el relé, como `TOGGLE`, y confirma el estado nuevo. |
| `E07` | REQ-014 (`stat/enchufe/POWER` no retenido) | `stat/enchufe/POWER` se publica retenido; `RESULT` no. Al arrancar sin `E07`, el simulador borra ese mensaje retenido antes de darse por sano, para no contaminar la variante siguiente. |
| `E08` | REQ-010 (adoptar el `TelePeriod` recibido) | Un `TelePeriod` válido se confirma en `RESULT` (y en las consultas), pero `tele/enchufe/STATE` sigue publicándose con el periodo anterior. |
| `E09` | REQ-002 (`STATE` con el campo `POWER`) | `tele/enchufe/STATE` se publica con su periodo, `Time`, `Uptime` y `UptimeSec`, pero sin el campo `POWER`. |
| `E10` | REQ-013 (`Offline` al perder la conexión) | El simulador se conecta sin última voluntad: si pierde la conexión (por ejemplo, con `desconectar` en `sim/enchufe/control`), el bróker no publica `Offline`. Sigue publicando `Online` al conectarse y `Offline` al parar de forma ordenada. |

Los requisitos que no se pueden comprobar con el bróker y el vocabulario de pruebas (por ejemplo, REQ-004, REQ-015, REQ-017, REQ-019 o REQ-021) no tienen error inyectado. REQ-003, REQ-018 y REQ-020 dependen del bróker y su ACL, no del enchufe, así que tampoco.
