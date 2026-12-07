# Diseño: validador y transformación

## Contexto

Ver `proposal.md` y las specs. La entrada es siempre una descripción que cumple el contrato `contrato-descripcion`; no hay IA en este cambio.

## Decisiones

### 1. Errores del schema y de reglas en el mismo formato

Los errores de `jsonschema` se convierten a `{ruta, codigo: "schema", mensaje}`. Las reglas se implementan como funciones puras, cada una con su `codigo`, que devuelven listas de errores. Se ordenan por `ruta` y `codigo` para que la salida sea determinista; los índices de la ruta se comparan como números, de modo que `/verificaciones/2` va antes que `/verificaciones/10`.

### 2. Una plantilla Jinja2 por tipo de paso

Cada paso se convierte en una llamada a la biblioteca `req2model.transformacion.pasos`, por ejemplo `pasos.esperar_mensaje(mqtt, "stat/enchufe/POWER", "ON", plazo_ms=1000)`. La lógica MQTT vive en la biblioteca, probada una vez, y las plantillas solo copian valores. Así las pruebas generadas son cortas y legibles para la revisión de los dos revisores de OE4.

### 3. Biblioteca de pasos probada contra un bróker en memoria

Para no depender del simulador ni del bróker con la ACL del enchufe, la biblioteca recibe un cliente MQTT con una interfaz mínima (`publicar`, `suscribir`, `conectar`). En las pruebas se usa un **doble**: un bróker en memoria que entrega mensajes, retiene los marcados como retenidos y puede rechazar conexiones o publicaciones. En la integración se usa el cliente real con paho-mqtt.

### 4. sysmlpy como control secundario

Si sysmlpy no acepta alguna construcción, se ajusta la plantilla; si el problema es de sysmlpy, se documenta y la comprobación queda como aviso, tal como prevé el planteamiento.

En la práctica, la orden `python -m req2model.transformacion` escribe el modelo aunque sysmlpy devuelva errores, los imprime por stderr como `aviso sysmlpy: …` y termina con código 0. Es intencionado: sysmlpy implementa SysML v2 solo en parte y puede rechazar texto válido, y un falso positivo no debe bloquear la ejecución de las pruebas, que es la que da el veredicto. El modelo del ejemplo del enchufe pasa la comprobación sin avisos.

### 5. La transformación sustituye las pruebas anteriores

Al escribir `pruebas/test_<dispositivo>.py`, la transformación borra los demás `test_*.py` que hubiera en `pruebas/` (después de escribir el nuevo, para no dejar la corrida sin pruebas si la escritura falla). Así, al regenerar una corrida (por ejemplo, con otro `dispositivo.id`) no se ejecutan pruebas de una versión anterior. Solo se borra después de que la descripción pase la validación.

### 6. Mensajes anteriores al paso

La sesión de pruebas se suscribe a todos los temas de salida al empezar, así que en las colas pueden quedar mensajes que no son respuesta al paso en curso. Para que no den veredictos falsos:

- `publicar` y `publicar_no_permitido` descartan los mensajes pendientes al empezar una serie de publicaciones seguidas: lo que llegó antes de la serie no es respuesta a ella. Entre dos publicaciones seguidas no se vacía nada, porque la respuesta a la primera puede llegar antes de la segunda (por ejemplo, `publicar POWER ON`, `publicar TelePeriod 10`, `esperar_mensaje stat/.../POWER ON`). Cualquier otro paso cierra la serie.
- `no_llega_mensaje` ignora los mensajes retenidos que el bróker entrega al suscribirse (por ejemplo, el `Online` de la LWT); una publicación durante el paso llega sin esa marca y sí cuenta.
- Si el bróker deniega una suscripción (código de fallo en el SUBACK), la biblioteca lanza `PermissionError` en lugar de esperar hasta el plazo, para que el problema de ACL no se confunda con un fallo del dispositivo.

## Riesgos y compromisos

- [La sintaxis exacta de `verify` en SysML v2 que acepta sysmlpy puede diferir del ejemplo del planteamiento] → Primera tarea: comprobarla con sysmlpy sobre una plantilla mínima.
- [Los tiempos de `periodicidad` con TelePeriod de 10 s alargan la prueba unos 30 s] → Aceptado; se documenta en el informe de tiempos.
