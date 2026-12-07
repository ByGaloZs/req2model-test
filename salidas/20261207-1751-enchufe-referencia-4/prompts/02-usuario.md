Dispositivo: `enchufe`.

## Requisitos (`requisitos.json`)

```json
[
  {
    "id": "REQ-001",
    "texto": "El enchufe debe encenderse al recibir la orden ON en cmnd/enchufe/POWER y confirmar su estado en stat/enchufe/POWER en menos de 1 segundo.",
    "tipo": "funcional",
    "fuente": "Tasmota, documentación MQTT y orden Power: https://tasmota.github.io/docs/MQTT/ y https://tasmota.github.io/docs/Commands/#power"
  },
  {
    "id": "REQ-002",
    "texto": "El enchufe debe publicar su telemetría en tele/enchufe/STATE con el periodo configurado por TelePeriod, incluyendo el campo POWER con valor ON u OFF.",
    "tipo": "funcional",
    "fuente": "Tasmota, orden TelePeriod y telemetría STATE: https://tasmota.github.io/docs/Commands/#teleperiod y https://tasmota.github.io/docs/MQTT/"
  },
  {
    "id": "REQ-003",
    "texto": "El bróker del enchufe debe rechazar las conexiones de clientes que no se autentiquen.",
    "tipo": "seguridad",
    "fuente": "ETSI EN 303 645 V2.1.1, cláusula 5.5 (comunicarse de forma segura): https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/"
  },
  {
    "id": "REQ-004",
    "texto": "El enchufe debe permitir actualizar su software de forma segura.",
    "tipo": "seguridad",
    "fuente": "ETSI EN 303 645 V2.1.1, cláusula 5.3 (mantener el software actualizado): https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/"
  },
  {
    "id": "REQ-005",
    "texto": "El enchufe debe apagarse al recibir la orden OFF en cmnd/enchufe/POWER y confirmar el estado OFF en stat/enchufe/POWER.",
    "tipo": "funcional",
    "fuente": "Tasmota, orden Power (valores 0/off, 1/on, 2/toggle): https://tasmota.github.io/docs/Commands/#control"
  },
  {
    "id": "REQ-006",
    "texto": "Al recibir la orden TOGGLE en cmnd/enchufe/POWER, el enchufe debe pasar al estado contrario al que tenía y confirmar el nuevo estado en stat/enchufe/POWER.",
    "tipo": "funcional",
    "fuente": "Tasmota, orden Power (valor 2/toggle): https://tasmota.github.io/docs/Commands/#control"
  },
  {
    "id": "REQ-007",
    "texto": "El enchufe debe aceptar las cargas 1 y 0 en cmnd/enchufe/POWER como equivalentes a ON y OFF.",
    "tipo": "funcional",
    "fuente": "Tasmota, orden Power (valores 0/off y 1/on): https://tasmota.github.io/docs/Commands/#control"
  },
  {
    "id": "REQ-008",
    "texto": "Tras cada orden de potencia, el enchufe debe publicar en stat/enchufe/RESULT un JSON cuyo campo POWER contiene el estado resultante.",
    "tipo": "funcional",
    "fuente": "Tasmota, documentación MQTT, ejemplos de flujo de órdenes (respuesta en RESULT y en POWER): https://tasmota.github.io/docs/MQTT/#examples"
  },
  {
    "id": "REQ-009",
    "texto": "Cuando recibe una carga vacía en cmnd/enchufe/POWER, el enchufe debe publicar su estado actual en stat/enchufe/POWER sin cambiarlo.",
    "tipo": "funcional",
    "fuente": "Tasmota, documentación MQTT, órdenes por MQTT (una carga vacía consulta el estado): https://tasmota.github.io/docs/MQTT/#commands-over-mqtt"
  },
  {
    "id": "REQ-010",
    "texto": "Al recibir en cmnd/enchufe/TelePeriod un entero entre 10 y 3600, el enchufe debe adoptarlo como periodo de telemetría en segundos y confirmarlo en stat/enchufe/RESULT con el campo TelePeriod.",
    "tipo": "funcional",
    "fuente": "Tasmota, orden TelePeriod (valores 10..3600 en segundos): https://tasmota.github.io/docs/Commands/#teleperiod"
  },
  {
    "id": "REQ-011",
    "texto": "Cada mensaje de telemetría en tele/enchufe/STATE debe incluir la hora (Time, en ISO 8601) y el tiempo que lleva en marcha (Uptime y UptimeSec).",
    "tipo": "funcional",
    "fuente": "Tasmota, orden Status (Status 11, mensaje de estado de TelePeriod) y documentación MQTT, campo Time de la telemetría: https://tasmota.github.io/docs/Commands/#status y https://tasmota.github.io/docs/MQTT/#examples"
  },
  {
    "id": "REQ-012",
    "texto": "Al conectarse al bróker, el enchufe debe publicar Online, retenido, en tele/enchufe/LWT.",
    "tipo": "funcional",
    "fuente": "Tasmota, documentación MQTT, tema LWT (Last Will and Testament): https://tasmota.github.io/docs/MQTT/#lwt-topic-last-will-and-testament"
  },
  {
    "id": "REQ-013",
    "texto": "Si el enchufe pierde la conexión con el bróker sin desconectarse de forma ordenada, en tele/enchufe/LWT debe publicarse Offline.",
    "tipo": "funcional",
    "fuente": "Tasmota, documentación MQTT, tema LWT (Last Will and Testament): https://tasmota.github.io/docs/MQTT/#lwt-topic-last-will-and-testament"
  },
  {
    "id": "REQ-014",
    "texto": "El enchufe no debe publicar su estado de potencia en stat/enchufe/POWER como mensaje retenido.",
    "tipo": "funcional",
    "fuente": "Tasmota, orden PowerRetain (desactivada por defecto) y mensajes MQTT retenidos: https://tasmota.github.io/docs/Commands/#powerretain y https://tasmota.github.io/docs/MQTT/#retained-mqtt-messages"
  },
  {
    "id": "REQ-015",
    "texto": "Tras un corte de alimentación, el enchufe debe recuperar el último estado guardado del relé.",
    "tipo": "funcional",
    "fuente": "Tasmota, orden PowerOnState (valor 3, comportamiento por defecto): https://tasmota.github.io/docs/Commands/#control"
  },
  {
    "id": "REQ-016",
    "texto": "Cada enchufe debe tener una contraseña única o definida por el usuario, y no una contraseña por defecto común a todos los dispositivos.",
    "tipo": "seguridad",
    "fuente": "ETSI EN 303 645 V2.1.1, cláusula 5.1 (sin contraseñas por defecto universales), provisión 5.1-1: https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/"
  },
  {
    "id": "REQ-017",
    "texto": "El enchufe debe hacer impracticables los ataques de fuerza bruta contra su autenticación a través de la red.",
    "tipo": "seguridad",
    "fuente": "ETSI EN 303 645 V2.1.1, cláusula 5.1 (sin contraseñas por defecto universales), provisión 5.1-5: https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/"
  },
  {
    "id": "REQ-018",
    "texto": "Ningún cliente distinto del propio enchufe debe poder publicar en sus temas de estado (stat/enchufe/...) ni de telemetría (tele/enchufe/...).",
    "tipo": "seguridad",
    "fuente": "ETSI EN 303 645 V2.1.1, cláusula 5.5 (comunicarse de forma segura): https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/"
  },
  {
    "id": "REQ-019",
    "texto": "El enchufe debe cifrar sus comunicaciones con criptografía de buenas prácticas.",
    "tipo": "seguridad",
    "fuente": "ETSI EN 303 645 V2.1.1, cláusula 5.5 (comunicarse de forma segura), provisión 5.5-1: https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/"
  },
  {
    "id": "REQ-020",
    "texto": "Los cambios de configuración del enchufe, como el periodo de telemetría, solo deben poder hacerlos clientes autenticados.",
    "tipo": "seguridad",
    "fuente": "ETSI EN 303 645 V2.1.1, cláusula 5.5 (comunicarse de forma segura), provisión 5.5-5: https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/"
  },
  {
    "id": "REQ-021",
    "texto": "El enchufe debe tener deshabilitadas las interfaces de red y lógicas que no usa.",
    "tipo": "seguridad",
    "fuente": "ETSI EN 303 645 V2.1.1, cláusula 5.6 (minimizar las superficies de ataque expuestas), provisión 5.6-1: https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/"
  }
]
```

## Contexto del dispositivo (`contexto.md`)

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

## Qué tienes que entregar

1. Un modelo SysML v2 (notación textual) del dispositivo con sus partes, sus requisitos
   y una verificación por cada requisito que se pueda probar (`verification def` con
   `verify` del requisito). Entrégalo en un único bloque de código ```sysml.
2. Un archivo de pruebas pytest que verifique los requisitos contra el dispositivo real
   a través del bróker MQTT, con el formato del ejemplo de abajo. Entrégalo en un único
   bloque de código ```python. Marca cada prueba con
   `@pytest.mark.verifica("REQ-NNN")` indicando el requisito que verifica.

Si un requisito no se puede probar por MQTT, dilo y no escribas una prueba para él.

## Ejemplo del formato de prueba (otro dispositivo)

```python
import os
import threading

import paho.mqtt.client as mqtt
import pytest

HOST = os.environ.get("MQTT_HOST", "localhost")
PUERTO = int(os.environ.get("MQTT_PUERTO", "1883"))
CONTRASENA = os.environ.get("MQTT_PRUEBAS_CONTRASENA", "pruebas-prueba-local")


def conectar():
    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    cliente.username_pw_set("pruebas", CONTRASENA)
    cliente.connect(HOST, PUERTO)
    cliente.loop_start()
    return cliente


@pytest.mark.verifica("REQ-007")
def test_la_lampara_confirma_el_brillo():
    recibido = threading.Event()
    cargas = []
    cliente = conectar()

    def al_recibir(_c, _u, mensaje):
        cargas.append(mensaje.payload.decode())
        recibido.set()

    cliente.on_message = al_recibir
    cliente.subscribe("stat/lampara/BRILLO")
    cliente.publish("cmnd/lampara/BRILLO", "50")
    try:
        assert recibido.wait(2.0), "no llegó la confirmación en 2 s"
        assert cargas[0] == "50"
    finally:
        cliente.loop_stop()
        cliente.disconnect()
```
