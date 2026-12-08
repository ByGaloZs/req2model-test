La descripción que enviaste con `submit_model` no es válida. Errores (`ruta` es un JSON Pointer dentro de la descripción):

```json
[
  {
    "ruta": "/verificaciones/0/pasos/3/comprobaciones/0",
    "codigo": "schema",
    "mensaje": "No cumple el schema (minProperties): {'igual': 'LOCKED'} does not have enough properties"
  },
  {
    "ruta": "/verificaciones/1/pasos/3/comprobaciones/0",
    "codigo": "schema",
    "mensaje": "No cumple el schema (minProperties): {'igual': 'UNLOCKED'} does not have enough properties"
  },
  {
    "ruta": "/verificaciones/2/pasos/3/comprobaciones/0",
    "codigo": "schema",
    "mensaje": "No cumple el schema (minProperties): {'igual': 'LOCKING'} does not have enough properties"
  },
  {
    "ruta": "/verificaciones/2/pasos/5/comprobaciones/0",
    "codigo": "schema",
    "mensaje": "No cumple el schema (minProperties): {'igual': 'LOCKED'} does not have enough properties"
  },
  {
    "ruta": "/verificaciones/3/pasos/3/comprobaciones/0",
    "codigo": "schema",
    "mensaje": "No cumple el schema (minProperties): {'igual': 'UNLOCKING'} does not have enough properties"
  },
  {
    "ruta": "/verificaciones/3/pasos/5/comprobaciones/0",
    "codigo": "schema",
    "mensaje": "No cumple el schema (minProperties): {'igual': 'UNLOCKED'} does not have enough properties"
  }
]
```

Corrige todos los errores y vuelve a llamar a `submit_model` con la descripción completa.
