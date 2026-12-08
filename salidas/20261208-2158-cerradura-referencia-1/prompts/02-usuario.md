Dispositivo: `cerradura`.

## Requisitos (`requisitos.json`)

```json
[
  {
    "id": "REQ-001",
    "texto": "Al recibir en cerradura/set la acción LOCK con el código correcto, la cerradura debe publicar LOCKED en cerradura/state en menos de 3 segundos.",
    "tipo": "funcional",
    "fuente": "Home Assistant, MQTT Lock, opciones payload_lock y state_locked: https://www.home-assistant.io/integrations/lock.mqtt/#configuration"
  },
  {
    "id": "REQ-002",
    "texto": "Al recibir en cerradura/set la acción UNLOCK con el código correcto, la cerradura debe publicar UNLOCKED en cerradura/state en menos de 3 segundos.",
    "tipo": "funcional",
    "fuente": "Home Assistant, MQTT Lock, opciones payload_unlock y state_unlocked: https://www.home-assistant.io/integrations/lock.mqtt/#configuration"
  },
  {
    "id": "REQ-003",
    "texto": "Mientras el cerrojo se mueve, la cerradura debe publicar en cerradura/state el estado intermedio LOCKING o UNLOCKING antes del estado final.",
    "tipo": "funcional",
    "fuente": "Home Assistant, MQTT Lock, opciones state_locking y state_unlocking: https://www.home-assistant.io/integrations/lock.mqtt/#configuration"
  },
  {
    "id": "REQ-004",
    "texto": "La cerradura debe publicar su estado en cerradura/state como mensaje retenido, para que un cliente que se suscribe después reciba el último estado.",
    "tipo": "funcional",
    "fuente": "Home Assistant, MQTT Lock, modo optimista y estado retenido (state_topic y retain): https://www.home-assistant.io/integrations/lock.mqtt/#configuration"
  },
  {
    "id": "REQ-005",
    "texto": "Al conectarse al bróker, la cerradura debe publicar online, retenido, en cerradura/availability.",
    "tipo": "funcional",
    "fuente": "Home Assistant, MQTT Lock, disponibilidad (availability_topic y payload_available): https://www.home-assistant.io/integrations/lock.mqtt/#configuration"
  },
  {
    "id": "REQ-006",
    "texto": "Si la cerradura pierde la conexión con el bróker sin desconectarse de forma ordenada, en cerradura/availability debe publicarse offline.",
    "tipo": "funcional",
    "fuente": "Home Assistant, MQTT Lock, disponibilidad (payload_not_available): https://www.home-assistant.io/integrations/lock.mqtt/#configuration"
  },
  {
    "id": "REQ-007",
    "texto": "La cerradura debe ignorar las órdenes de cerradura/set con una acción distinta de LOCK y UNLOCK, sin cambiar de estado ni publicar nada.",
    "tipo": "funcional",
    "fuente": "Home Assistant, MQTT Lock, plantilla de órdenes (command_template con value y code) y ejemplo de configuración completa: https://www.home-assistant.io/integrations/lock.mqtt/#full-configuration"
  },
  {
    "id": "REQ-008",
    "texto": "La cerradura debe ignorar las órdenes de cerradura/set sin código o con un código incorrecto, sin cambiar de estado ni publicar nada.",
    "tipo": "seguridad",
    "fuente": "Home Assistant, MQTT Lock, opción code_format; ETSI EN 303 645 V2.1.1, cláusula 5.5 (comunicarse de forma segura): https://www.home-assistant.io/integrations/lock.mqtt/#configuration y https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/"
  },
  {
    "id": "REQ-009",
    "texto": "El bróker de la cerradura debe rechazar las conexiones de clientes que no se autentiquen.",
    "tipo": "seguridad",
    "fuente": "ETSI EN 303 645 V2.1.1, cláusula 5.5 (comunicarse de forma segura): https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/"
  },
  {
    "id": "REQ-010",
    "texto": "Ningún cliente distinto de la propia cerradura debe poder publicar en cerradura/state ni en cerradura/availability.",
    "tipo": "seguridad",
    "fuente": "ETSI EN 303 645 V2.1.1, cláusula 5.5 (comunicarse de forma segura): https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/"
  },
  {
    "id": "REQ-011",
    "texto": "La cerradura debe hacer impracticables los ataques de fuerza bruta contra su código.",
    "tipo": "seguridad",
    "fuente": "ETSI EN 303 645 V2.1.1, cláusula 5.1 (sin contraseñas por defecto universales), provisión 5.1-5: https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/"
  }
]
```

## Contexto del dispositivo (`contexto.md`)

# Contexto del dispositivo: cerradura inteligente

Cerradura inteligente con un cerrojo motorizado que se controla por MQTT, con los temas y mensajes de la [integración MQTT Lock de Home Assistant](https://www.home-assistant.io/integrations/lock.mqtt/). El dispositivo se llama `cerradura`. El bróker no admite conexiones anónimas y aplica una ACL por usuario.

Es un dato de entrada para la herramienta, no código.

## Partes

- **Cerrojo:** bloquea o desbloquea la puerta. Tarda alrededor de 1 segundo en moverse.
- **Cliente MQTT:** recibe órdenes y publica el estado y la disponibilidad.

## Temas

| Tema | Dirección | Formato | Para qué |
|---|---|---|---|
| `cerradura/set` | entrada | JSON | Orden: `{"action":"LOCK","code":"1234"}` o `{"action":"UNLOCK","code":"1234"}`. |
| `cerradura/state` | salida, retenido | texto | Estado del cerrojo: `LOCKING`, `LOCKED`, `UNLOCKING` o `UNLOCKED`. |
| `cerradura/availability` | salida, retenido | texto | `online` al conectarse; `offline` como última voluntad si pierde la conexión sin DISCONNECT. |

## Mensajes

- Bloquear: publicar `{"action":"LOCK","code":"1234"}` en `cerradura/set`. La cerradura publica `LOCKING` en `cerradura/state` y, cuando el cerrojo termina de moverse (alrededor de 1 segundo después), `LOCKED`.
- Desbloquear: igual, con `"action":"UNLOCK"`. Publica `UNLOCKING` y luego `UNLOCKED`.
- El código es una cadena de 4 dígitos (`code_format` `^\d{4}$`). En el banco de pruebas, el código correcto es `1234`.
- Al arrancar, la cerradura está bloqueada y publica `LOCKED`, retenido, en `cerradura/state`.

Los nombres de las acciones y de los estados son los valores por defecto de Home Assistant (`payload_lock`, `payload_unlock`, `state_locked`, `state_unlocked`, `state_locking`, `state_unlocking`), y la orden en JSON sigue el `command_template` del ejemplo de configuración completa.

## Vocabulario

- **Orden:** mensaje JSON en `cerradura/set` con la acción (`action`) y el código (`code`).
- **Estado:** lo que publica la cerradura en `cerradura/state`.
- **Estado intermedio:** `LOCKING` o `UNLOCKING`, mientras el cerrojo se mueve.
- **Código:** cadena de 4 dígitos que autoriza una orden.
- **Disponibilidad:** `online` u `offline` en `cerradura/availability`.
- **Retenido:** el bróker guarda el último mensaje del tema y se lo entrega a cada cliente que se suscribe después.
- **Última voluntad (LWT):** mensaje que la cerradura deja al bróker al conectarse y que el bróker publica si la conexión se pierde sin DISCONNECT.

## Banco de pruebas

El banco de pruebas tiene el tema `sim/cerradura/control`. Al publicar `desconectar`, el simulador corta la conexión sin DISCONNECT y vuelve a conectarse a los 2 segundos. Este tema es del banco de pruebas, no del dispositivo, y solo lo usan las pruebas de última voluntad.

## Usuarios del bróker

| Usuario | Escribe en | Lee de |
|---|---|---|
| `cerradura` | `cerradura/state`, `cerradura/availability` | `cerradura/set`, `sim/cerradura/control` |
| `pruebas` | `cerradura/set`, `sim/cerradura/control` | `cerradura/state`, `cerradura/availability` |

Las pruebas se conectan con el usuario `pruebas`. Cualquier otra publicación o suscripción se deniega, y una conexión sin credenciales se rechaza.

## Fuentes

- Home Assistant, integración MQTT Lock: https://www.home-assistant.io/integrations/lock.mqtt/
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
