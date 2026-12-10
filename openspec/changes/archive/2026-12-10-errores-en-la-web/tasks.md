# Tareas

- [x] 1.1 `GET /api/corridas/{corrida}/errores` con la regla de detección de `evaluacion`; verificar con `TestClient` (detectado, no detectado, sin ejecutar, sin `correcto.json`).
- [x] 1.2 Ejecución con error para la demo y turnos por simulador; verificar con `TestClient` (solo demo, solo el error de la demo, después de `correcto`, `MQTT_HOST` del enchufe con error, paso `espera`).
- [x] 2.1 Sección "Errores inyectados" en "Informe" y "Ejecutar con E03" en la demo; verificar con Vitest y `npm run build`.
- [x] 3.1 Servicios `broker-con-error` y `enchufe-con-error`; verificar con Docker que una corrida de la demo detecta `E03`.
