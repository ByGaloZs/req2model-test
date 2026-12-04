# Tareas

## 1. Revisión del contrato

- [x] 1.1 Revisar entre los cuatro `borradores/descripcion.schema.json`, `borradores/enchufe.descripcion.json` y las specs de este cambio, y recoger los cambios acordados en los borradores; verificar con la aprobación de los cuatro en la PR.

## 2. Schema, ejemplo y prueba

- [x] 2.1 Añadir `jsonschema` con versión exacta al extra `dev` de `backend/pyproject.toml` y regenerar `requirements.lock`; verificar con `pip install -r requirements.lock -e '.[dev]'` en un venv limpio.
- [x] 2.2 Copiar los borradores a `schemas/descripcion.schema.json` y `ejemplos/enchufe.descripcion.json`; verificar que el schema es válido con `Draft202012Validator.check_schema`.
- [x] 2.3 Escribir `backend/tests/test_contrato.py`: el ejemplo valida contra el schema, y descripciones mutadas (paso inventado, espera sin plazo, propiedad desconocida) no validan; verificar con `pytest` en local y en CI.

## 3. Entradas y documentación

- [x] 3.1 Crear `entradas/enchufe/requisitos.json` con los 4 requisitos del ejemplo (con `tipo` y `fuente`) y `entradas/enchufe/contexto.md` con los temas y mensajes de `contrato-enchufe`, y una prueba de formato de `entradas/*/requisitos.json` (ids únicos, campos obligatorios); verificar con `pytest`.
- [x] 3.2 Crear `salidas/README.md` con la estructura de `salidas-guardadas`; verificar que enlaza a la spec.
- [x] 3.3 Escribir `docs/adr/0002-contrato-descripcion.md` (contrato, versionado del schema, carpetas de datos en la raíz y `REQ2MODEL_RAIZ`) y añadirlo a `nav` en `mkdocs.yml`; verificar con `mkdocs build --strict`.

## Seguimiento del flujo

- Archivar este cambio antes de que se archive cualquier otro, con `main` actualizado.
- Avisar al equipo cuando esté en `main`: a partir de ahí los demás cambios trabajan contra `schemas/` y `ejemplos/`.
