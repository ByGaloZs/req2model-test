# Salidas guardadas

Cada corrida de la herramienta o de la referencia de IA directa se guarda aquí, en el repositorio. Así el pipeline funciona sin credenciales de Copilot y la evaluación se puede reproducir.

La estructura la fija la spec [`salidas-guardadas`](../openspec/specs/salidas-guardadas/spec.md). Mientras el cambio `contrato-descripcion` no esté archivado, la spec está en [`openspec/changes/contrato-descripcion/specs/salidas-guardadas/spec.md`](../openspec/changes/contrato-descripcion/specs/salidas-guardadas/spec.md). Si la spec y este archivo no coinciden, manda la spec.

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
├── prompts/                cada mensaje enviado al LLM, en orden:
│   ├── 01-sistema.md       01-sistema.md, 02-usuario.md, 03-correccion.md…
│   └── …
├── respuestas/             cada respuesta del LLM en bruto
├── descripcion.json        solo rama herramienta: la descripción final
├── validacion.json         solo rama herramienta: lista de errores de cada intento
│                           ({ruta, codigo, mensaje}, spec descripcion-estructurada)
├── modelo.sysml            modelo SysML v2
├── pruebas/
│   └── test_<dispositivo>.py
├── resultados/
│   ├── correcto.json       ejecución contra el simulador correcto
│   └── E01.json …          ejecución contra cada error inyectado
│                           lista de {prueba, verifica (REQ-NNN o null),
│                           resultado (pasa, falla o error)}
└── informe.json            por requisito: id, veredicto (cumple, falla o sin_prueba),
                            elemento_modelo (o null) y pruebas
```

## Nombres trazables (rama herramienta)

| Origen | En `modelo.sysml` | En `pruebas/` |
|---|---|---|
| Requisito `REQ-001` | `requirement def REQ_001` | Marcador `@pytest.mark.verifica("REQ-001")` |
| Verificación `VER-001` | `verification def VER_001` con `verify` del requisito | Función `test_VER_001` |

## Reglas

- No edites a mano una corrida guardada: es el registro de lo que produjo el LLM.
- Las corridas no llevan credenciales. Los prompts y las respuestas no deben contener tokens ni contraseñas.
