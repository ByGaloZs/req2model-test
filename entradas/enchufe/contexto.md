# Contexto del dispositivo: enchufe inteligente

Enchufe inteligente con un relé que se controla por MQTT, con los temas y mensajes de la [documentación MQTT de Tasmota](https://tasmota.github.io/docs/MQTT/). El tema de dispositivo es `enchufe`. El bróker no admite conexiones anónimas y aplica una ACL por usuario.

Es un dato de entrada para la herramienta, no código. La interfaz completa está en la spec `contrato-enchufe`.

## Partes

- **Relé:** conmuta la carga conectada al enchufe. Tiene dos estados: encendido (`ON`) y apagado (`OFF`).
- **Cliente MQTT:** recibe órdenes y publica el estado y la telemetría.

## Temas

| Tema | Dirección | Formato | Para qué |
|---|---|---|---|
| `cmnd/enchufe/POWER` | entrada | texto | Orden de potencia: `ON`, `OFF`, `TOGGLE`, `1`, `0` o `2`, sin distinguir mayúsculas. Una carga vacía consulta el estado sin cambiarlo. Cualquier otra carga se ignora. |
| `cmnd/enchufe/TelePeriod` | entrada | texto | Periodo de telemetría en segundos: un entero entre 10 y 3600. |
| `stat/enchufe/POWER` | salida | texto | Estado del relé tras una orden o una consulta: `ON` u `OFF`. No es retenido. |
| `stat/enchufe/RESULT` | salida | JSON | Resultado de una orden: `{"POWER":"ON"}` o `{"TelePeriod":30}`. |
| `tele/enchufe/STATE` | salida | JSON | Telemetría periódica cada `TelePeriod` segundos. |
| `tele/enchufe/LWT` | salida, retenido | texto | `Online` al conectarse; `Offline` como última voluntad si pierde la conexión sin DISCONNECT. |

## Mensajes

- Encender: publicar `ON` en `cmnd/enchufe/POWER`. El enchufe responde `{"POWER":"ON"}` en `stat/enchufe/RESULT` y `ON` en `stat/enchufe/POWER`.
- Apagar: igual, con `OFF`.
- Cambiar el periodo: publicar `30` en `cmnd/enchufe/TelePeriod`. El enchufe responde `{"TelePeriod":30}` en `stat/enchufe/RESULT`.
- Telemetría en `tele/enchufe/STATE`, con al menos estos campos:

    ```json
    {"Time": "2026-12-04T10:00:00", "Uptime": "0T00:01:00", "UptimeSec": 60, "POWER": "ON"}
    ```

    `Time` va en ISO 8601, `Uptime` es el tiempo en marcha con la forma `<días>T<hh>:<mm>:<ss>`, `UptimeSec` es ese mismo tiempo en segundos (entero) y `POWER` vale `ON` u `OFF`.

## Vocabulario

- **Orden** (`cmnd/…`): mensaje que se envía al enchufe para que haga algo o informe de algo.
- **Estado** (`stat/…`): respuesta del enchufe a una orden o a una consulta.
- **Telemetría** (`tele/…`): mensajes que el enchufe publica por su cuenta, sin que nadie se lo pida.
- **Consulta:** orden con carga vacía; el enchufe responde con su estado sin cambiarlo.
- **Retenido:** el bróker guarda el último mensaje del tema y se lo entrega a cada cliente que se suscribe después.
- **Última voluntad (LWT):** mensaje que el enchufe deja al bróker al conectarse y que el bróker publica si la conexión se pierde sin DISCONNECT.
- **TelePeriod:** periodo, en segundos, entre dos mensajes de telemetría.
- **Relé encendido / apagado:** estados `ON` / `OFF` del enchufe.

## Diferencias con un Tasmota real

- `TelePeriod` vale **10 segundos por defecto** en lugar de 300, para que las pruebas sean rápidas.
- El banco de pruebas tiene el tema `sim/enchufe/control`. Al publicar `desconectar`, el simulador corta la conexión sin DISCONNECT y vuelve a conectarse a los 2 segundos. Este tema es del banco de pruebas, no del dispositivo, y solo lo usan las pruebas de última voluntad.

## Usuarios del bróker

| Usuario | Escribe en | Lee de |
|---|---|---|
| `enchufe` | `stat/enchufe/#`, `tele/enchufe/#` | `cmnd/enchufe/#`, `sim/enchufe/control` |
| `pruebas` | `cmnd/enchufe/#`, `sim/enchufe/control` | `stat/enchufe/#`, `tele/enchufe/#` |

Las pruebas se conectan con el usuario `pruebas`. Cualquier otra publicación o suscripción se deniega, y una conexión sin credenciales se rechaza.

## Fuentes

- Documentación MQTT de Tasmota: https://tasmota.github.io/docs/MQTT/
- Órdenes de Tasmota (`Power`, `TelePeriod`, `PowerRetain`, `PowerOnState`, `Status`): https://tasmota.github.io/docs/Commands/
- ETSI EN 303 645 V2.1.1, requisitos de ciberseguridad para dispositivos IoT de consumo: https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/
