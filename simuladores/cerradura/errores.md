# Errores inyectados de la cerradura

Se activan con `CERRADURA_ERRORES`, una lista separada por comas (`CERRADURA_ERRORES=E01` o `E01,E03`). Sin la variable, el simulador es el correcto. Un identificador desconocido hace que el simulador no arranque.

Cada error cambia **solo** el comportamiento descrito; el resto es el del simulador correcto. Estos identificadores no aparecen en `entradas/cerradura/` ni en nada de lo que recibe la IA. Cada uno incumple un requisito distinto de `entradas/cerradura/requisitos.json`.

| Id | Requisito que incumple | Comportamiento erróneo |
|---|---|---|
| `E01` | REQ-001 (`LOCKED` en menos de 3 s) | Tras `LOCK`, el cerrojo tarda 4 s en lugar de 1: `LOCKING` llega enseguida y `LOCKED` a los 4 s. `UNLOCK` no cambia. |
| `E02` | REQ-008 (ignorar órdenes sin el código correcto) | `UNLOCK` se acepta con cualquier código o sin código. `LOCK` sigue exigiendo el código correcto. |
| `E03` | REQ-004 (estado retenido) | `cerradura/state` se publica sin retener, también el estado de arranque. Al arrancar sin `E03`, el simulador vuelve a dejar retenido su estado y no queda rastro. |
| `E04` | REQ-006 (`offline` al perder la conexión) | El simulador se conecta sin última voluntad: si pierde la conexión (por ejemplo, con `desconectar` en `sim/cerradura/control`), el bróker no publica `offline`. Sigue publicando `online` al conectarse y `offline` al parar de forma ordenada. |
| `E05` | REQ-003 (estado intermedio) | No publica `LOCKING` ni `UNLOCKING`: solo el estado final, con el mismo retardo. |
| `E06` | REQ-007 (ignorar acciones desconocidas) | Una orden con el código correcto y una acción distinta de `LOCK` y `UNLOCK` (por ejemplo, `OPEN`) desbloquea la cerradura. Sin el código correcto se sigue ignorando. |

REQ-002, REQ-005 y REQ-011 no tienen error inyectado. REQ-009 y REQ-010 dependen del bróker y su ACL, no de la cerradura.
