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
