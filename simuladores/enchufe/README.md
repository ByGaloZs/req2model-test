# Enchufe simulado

Enchufe inteligente según la spec `contrato-enchufe` (documentación MQTT de Tasmota). Es el dispositivo contra el que se ejecutan las pruebas generadas.

| Tema | Dirección | Qué |
|---|---|---|
| `cmnd/enchufe/POWER` | entrada | `ON`, `OFF`, `TOGGLE`, `1`, `0`, `2` (sin distinguir mayúsculas); vacío = consulta |
| `stat/enchufe/RESULT` | salida | `{"POWER":"ON"}` tras cada orden válida o consulta |
| `stat/enchufe/POWER` | salida | `ON` u `OFF` tras cada orden válida o consulta |
| `tele/enchufe/LWT` | salida, retenido | `Online` al conectar; `Offline` como última voluntad y al parar |

Pendiente (tarea 3.2): `cmnd/enchufe/TelePeriod`, `tele/enchufe/STATE` y `sim/enchufe/control`.

## Ejecutar

Con el sistema completo, es el servicio `enchufe` de `docker-compose.yml` (usuario `enchufe` del bróker). Para activar errores inyectados ([errores.md](errores.md)):

```bash
ENCHUFE_ERRORES=E01 docker compose up --build --wait
```

## Pruebas

Las pruebas arrancan su propio simulador, así que necesitan el bróker **sin** el servicio `enchufe`:

```bash
docker compose up --build --wait broker
cd simuladores/enchufe
pip install -r requirements-dev.txt
pytest
```

`tests/test_logica.py` no necesita bróker. El resto usa como doble de las pruebas generadas un cliente paho con el usuario `pruebas`.
