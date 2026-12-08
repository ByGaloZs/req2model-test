# Salidas guardadas

Cada corrida de la herramienta o de la referencia de IA directa se guarda aquí, en el repositorio. Así el pipeline funciona sin credenciales de Copilot y la evaluación se puede reproducir.

La estructura la fija la spec [`salidas-guardadas`](../openspec/specs/salidas-guardadas/spec.md). Si la spec y este archivo no coinciden, manda la spec.

## Una carpeta por corrida

El nombre de cada carpeta es `AAAAMMDD-HHMM-<dispositivo>-<rama>-<n>`:

- `<rama>` es `herramienta` o `referencia`.
- `<n>` es el número de repetición.

Por ejemplo, `20261206-1030-enchufe-herramienta-1/`.

```
salidas/<corrida>/
├── meta.json               corrida, rama, dispositivo, fecha (ISO 8601 con zona),
│                           llm {modelo, version}, sdk {nombre, version},
│                           entradas {requisitos, contexto}, intentos,
│                           valida (booleano; null en la rama referencia)
│                           y los campos adicionales (abajo)
├── prompts/                cada mensaje enviado al LLM, en orden:
│   ├── 01-sistema.md       01-sistema.md, 02-usuario.md, 03-correccion.md…
│   └── …
├── respuestas/             cada respuesta del LLM en bruto, con el número
│   ├── 02-respuesta.md     de su prompt: el texto del turno de 02-usuario.md
│   ├── 02-submit_model.json  argumentos de la llamada a submit_model de ese turno
│   └── …                   (02-submit_model-2.json si hubo varias)
├── descripcion.json        solo rama herramienta: la descripción final
├── validacion.json         solo rama herramienta: un objeto por intento (abajo)
├── modelo.sysml            modelo SysML v2
├── pruebas/
│   └── test_<dispositivo>.py
├── resultados/
│   ├── correcto.json       ejecución contra el simulador correcto
│   └── E01.json …          ejecución contra cada error inyectado
│                           lista de {prueba, verifica (REQ-NNN o null),
│                           resultado (pasa, falla o error)}
│                           (una entrada por requisito si la prueba
│                           lleva varios marcadores verifica)
└── informe.json            por requisito: id, veredicto (cumple, falla o sin_prueba),
                            elemento_modelo (o null) y pruebas
```

## Campos adicionales de `meta.json`

Además de los obligatorios, `meta.json` solo puede llevar estos. `validador` es obligatorio en la rama herramienta; los demás, solo si aplican. Cualquier otro campo necesita un cambio del contrato.

| Campo | Rama | Forma |
|---|---|---|
| `max_intentos` | herramienta | Número máximo de intentos con que se lanzó, por ejemplo `3` |
| `validador` | herramienta (**obligatorio**) | `completo` (schema y reglas, `req2model.validacion.validar`) o `solo_schema` (el doble que solo aplica el JSON Schema). La evaluación no usa corridas con `solo_schema` |
| `extraccion` | referencia | `{"modelo": bool, "pruebas": bool}`: si la respuesta tenía bloque SysML y bloque Python |
| `aviso_modelo` | referencia | `{"modelo_referencia": "m2", "modelos_herramienta": ["m1"]}`, solo si el modelo no coincide con el de las corridas de la herramienta del mismo dispositivo |

## `validacion.json` (rama herramienta)

Una lista con un objeto por intento, en orden. Los errores tienen el formato de la spec `descripcion-estructurada` (`ruta`, `codigo`, `mensaje`) y el intento válido tiene la lista vacía:

```json
[
  {"intento": 1, "errores": [{"ruta": "/verificaciones/0/pasos/0", "codigo": "tema_no_declarado", "mensaje": "…"}]},
  {"intento": 2, "errores": []}
]
```

Los errores que produce la generación y no el validador (`sin_submit_model`, `sin_descripcion` y `json_invalido`) llevan `ruta` vacía. Un turno que responde solo con texto cuenta como intento con el error `sin_submit_model`.

## Comprobar la estructura

```bash
cd backend && python -m pytest tests/test_corridas_guardadas.py
```

Comprueba cada corrida de esta carpeta según la spec. Sin corridas guardadas, la prueba se salta.

## Nombres trazables (rama herramienta)

| Origen | En `modelo.sysml` | En `pruebas/` |
|---|---|---|
| Requisito `REQ-001` | `requirement def REQ_001` | Marcador `@pytest.mark.verifica("REQ-001")` |
| Verificación `VER-001` | `verification def VER_001` con `verify` del requisito | Función `test_VER_001` |

## Reglas

- No edites a mano una corrida guardada: es el registro de lo que produjo el LLM.
- Las corridas no llevan credenciales. Los prompts y las respuestas no deben contener tokens ni contraseñas.
