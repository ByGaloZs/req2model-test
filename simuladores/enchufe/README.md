# Enchufe simulado

Enchufe inteligente según la spec `contrato-enchufe` (documentación MQTT de Tasmota). Es el dispositivo contra el que se ejecutan las pruebas generadas.

| Tema | Dirección | Qué |
|---|---|---|
| `cmnd/enchufe/POWER` | entrada | `ON`, `OFF`, `TOGGLE`, `1`, `0`, `2` (sin distinguir mayúsculas); vacío = consulta |
| `cmnd/enchufe/TelePeriod` | entrada | Entero de 10 a 3600 (segundos); vacío = consulta; cualquier otra carga se ignora |
| `stat/enchufe/RESULT` | salida | `{"POWER":"ON"}` tras cada orden de potencia o consulta; `{"TelePeriod":30}` tras cada orden de periodo o consulta |
| `stat/enchufe/POWER` | salida | `ON` u `OFF` tras cada orden válida o consulta |
| `tele/enchufe/STATE` | salida | Cada `TelePeriod` segundos (10 por defecto): `{"Time":"2026-12-07T10:00:00","Uptime":"0T00:01:00","UptimeSec":60,"POWER":"ON"}` |
| `tele/enchufe/LWT` | salida, retenido | `Online` al conectar; `Offline` como última voluntad y al parar |
| `sim/enchufe/control` | entrada (banco de pruebas) | `desconectar`: cierra la conexión sin DISCONNECT (el bróker publica `Offline`) y vuelve a conectarse a los 2 segundos |

Un periodo nuevo cuenta desde que llega la orden. `Time` es la hora del contenedor, sin zona (como en Tasmota).

Al conectarse, el simulador borra cualquier `stat/enchufe/POWER` retenido (lo deja el error `E07`) y solo se da por sano cuando el bróker confirma ese borrado.

## Ejecutar

Con el sistema completo, es el servicio `enchufe` de `docker-compose.yml` (usuario `enchufe` del bróker). Para activar errores inyectados ([errores.md](errores.md)):

```bash
ENCHUFE_ERRORES=E01 docker compose up --build --wait
```

Hay diez errores, de `E01` a `E10`; se pueden combinar (`ENCHUFE_ERRORES=E02,E05`).

## Pruebas

Las pruebas arrancan su propio simulador, así que necesitan el bróker **sin** el servicio `enchufe`:

```bash
docker compose up --build --wait broker
cd simuladores/enchufe
pip install -r requirements-dev.txt
pytest
```

`tests/test_logica.py` y las pruebas `test_logica_*` de `tests/test_errores.py` no necesitan bróker (`pytest -m "not broker"`). El resto usa como doble de las pruebas generadas un cliente paho con el usuario `pruebas`. Las de `tests/test_telemetria_control.py` y las de `E08` y `E09` en `tests/test_errores.py` esperan periodos reales de telemetría; la batería completa tarda unos dos minutos.
