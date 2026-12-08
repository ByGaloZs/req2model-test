# Cerradura simulada

Cerradura inteligente según la [integración MQTT Lock de Home Assistant](https://www.home-assistant.io/integrations/lock.mqtt/), con los valores por defecto de sus opciones. Es el dispositivo del análisis de generalización (cambio OpenSpec `cerradura-evaluacion`): no se usa durante el desarrollo de la herramienta.

| Tema | Dirección | Qué |
|---|---|---|
| `cerradura/set` | entrada | JSON `{"action":"LOCK","code":"1234"}` o `{"action":"UNLOCK","code":"1234"}`; cualquier otra orden, sin código o con un código incorrecto se ignora |
| `cerradura/state` | salida, retenido | `LOCKING` o `UNLOCKING` al empezar a moverse y `LOCKED` o `UNLOCKED` 1 s después; `LOCKED` al arrancar |
| `cerradura/availability` | salida, retenido | `online` al conectar; `offline` como última voluntad y al parar |
| `sim/cerradura/control` | entrada (banco de pruebas) | `desconectar`: cierra la conexión sin DISCONNECT y vuelve a conectarse a los 2 s. `restablecer`: vuelve a bloqueada (publica `LOCKED`) y cancela el movimiento en curso |

Una orden nueva o `restablecer` cancela el estado final pendiente de la orden anterior. El simulador se da por sano cuando el bróker confirma su estado de arranque.

## Ejecutar

No forma parte del comando único: es el servicio `cerradura` del perfil `evaluacion` (usuario `cerradura` del bróker). Para activar errores inyectados ([errores.md](errores.md)):

```bash
CERRADURA_ERRORES=E01 docker compose --profile evaluacion up --build --wait cerradura
```

## Pruebas

Las pruebas arrancan su propio simulador, así que necesitan el bróker **sin** el servicio `cerradura`:

```bash
docker compose up --build --wait broker
cd simuladores/cerradura
pip install -r requirements-dev.txt
pytest
```

`tests/test_logica.py` y las pruebas `test_logica_*` de `tests/test_errores.py` no necesitan bróker (`pytest -m "not broker"`). El resto usa como doble de las pruebas generadas un cliente paho con el usuario `pruebas`.
