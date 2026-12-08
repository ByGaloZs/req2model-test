La descripción que enviaste con `submit_model` no es válida. Errores (`ruta` es un JSON Pointer dentro de la descripción):

```json
[
  {
    "ruta": "/verificaciones/6/pasos/0/pasos/1",
    "codigo": "schema",
    "mensaje": "El elemento no encaja en ninguna de las formas permitidas (revisa el campo 'tipo' y los campos obligatorios de ese tipo): {'tipo': 'no_llega_mensaje', 'tema': 'cerradura/state', 'durante_ms': 2000} is not valid under any of the given schemas"
  },
  {
    "ruta": "/verificaciones/6/pasos/0/pasos/2",
    "codigo": "schema",
    "mensaje": "El elemento no encaja en ninguna de las formas permitidas (revisa el campo 'tipo' y los campos obligatorios de ese tipo): {'tipo': 'no_llega_mensaje', 'tema': 'cerradura/availability', 'durante_ms': 2000} is not valid under any of the given schemas"
  }
]
```

Corrige todos los errores y vuelve a llamar a `submit_model` con la descripción completa.
