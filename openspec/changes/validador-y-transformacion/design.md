# Diseño: validador y transformación

## Contexto

Ver `proposal.md` y las specs. La entrada es siempre una descripción que cumple el contrato `contrato-descripcion`; no hay IA en este cambio.

## Decisiones

### 1. Errores del schema y de reglas en el mismo formato

Los errores de `jsonschema` se convierten a `{ruta, codigo: "schema", mensaje}`. Las reglas se implementan como funciones puras, cada una con su `codigo`, que devuelven listas de errores. Se ordenan por `ruta` y `codigo` para que la salida sea determinista.

### 2. Una plantilla Jinja2 por tipo de paso

Cada paso se convierte en una llamada a la biblioteca `req2model.transformacion.pasos`, por ejemplo `pasos.esperar_mensaje(mqtt, "stat/enchufe/POWER", "ON", plazo_ms=1000)`. La lógica MQTT vive en la biblioteca, probada una vez, y las plantillas solo copian valores. Así las pruebas generadas son cortas y legibles para la revisión de los dos revisores de OE4.

### 3. Biblioteca de pasos probada contra un bróker en memoria

Para no depender del simulador ni del bróker con la ACL del enchufe, la biblioteca recibe un cliente MQTT con una interfaz mínima (`publicar`, `suscribir`, `conectar`). En las pruebas se usa un **doble**: un bróker en memoria que entrega mensajes, retiene los marcados como retenidos y puede rechazar conexiones o publicaciones. En la integración se usa el cliente real con paho-mqtt.

### 4. sysmlpy como control secundario

Si sysmlpy no acepta alguna construcción, se ajusta la plantilla; si el problema es de sysmlpy, se documenta y la comprobación queda como aviso, tal como prevé el planteamiento.

## Riesgos y compromisos

- [La sintaxis exacta de `verify` en SysML v2 que acepta sysmlpy puede diferir del ejemplo del planteamiento] → Primera tarea: comprobarla con sysmlpy sobre una plantilla mínima.
- [Los tiempos de `periodicidad` con TelePeriod de 10 s alargan la prueba unos 30 s] → Aceptado; se documenta en el informe de tiempos.
