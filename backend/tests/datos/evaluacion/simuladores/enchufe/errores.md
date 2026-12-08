# Errores inyectados sintéticos

| Id | Requisito que incumple | Comportamiento erróneo |
|---|---|---|
| `E01` | REQ-001 (encender en < 1 s) | Responde 2 segundos tarde. |
| `E02` | REQ-002 (apagar con OFF) | No apaga con OFF. |
| `E03` | REQ-003 (conmutar con TOGGLE) | TOGGLE siempre enciende. |
| `E04` | REQ-004 (rechazar anónimos) | Acepta conexiones sin credenciales. |
