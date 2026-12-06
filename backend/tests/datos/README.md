# Datos de prueba

Corridas de ejemplo **escritas a mano** para probar la ejecución, el informe, la API y la web sin esperar al resto del flujo (cambio `informe-web`, tarea 1.1). No las ha generado ningún LLM y no se usan en la evaluación.

Esta carpeta hace de raíz de datos (`REQ2MODEL_RAIZ`) en las pruebas:

```
datos/
├── entradas/enchufe/     los 4 requisitos del ejemplo del contrato y un contexto mínimo
└── salidas/
    ├── 20261206-1030-enchufe-herramienta-1/   2 intentos, el segundo válido
    └── 20261206-1035-enchufe-referencia-1/    IA directa: nombres libres y una prueba sin marcador
```

Las pruebas de cada corrida no usan el bróker: hablan con un enchufe de juguete que está en el propio archivo. En las dos corridas una prueba falla a propósito.

| Corrida | REQ-001 | REQ-002 | REQ-003 | REQ-004 |
|---|---|---|---|---|
| herramienta | cumple | cumple | falla | sin prueba |
| referencia | cumple | sin prueba (la prueba no dice qué verifica) | falla | sin prueba |

`test_corridas_ejemplo.py` comprueba su estructura contra la spec `salidas-guardadas`.
