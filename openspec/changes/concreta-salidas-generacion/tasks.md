# Tareas

## 1. Revisión

- [ ] 1.1 Revisar la propuesta entre los cuatro (D y B en particular, que leen `validacion.json` y `meta.json`); verificar con la aprobación de la PR por las cuatro personas.

## 2. Documentación

- [x] 2.1 Actualizar `salidas/README.md` con la forma de `validacion.json`, los nombres de `respuestas/` y los campos opcionales de `meta.json`; verificar que coincide con la spec modificada.

## 3. Pruebas del contrato

- [x] 3.1 Añadir a `backend/tests/` una comprobación de estructura de corrida reutilizable (la de `tests/generacion/test_generacion_salidas.py`, movida a un módulo común) que compruebe la forma de `validacion.json`, los nombres de `respuestas/` y que `meta.json` no tiene campos fuera de los obligatorios y los opcionales; verificar con `pytest` sobre una corrida generada con el doble y en CI.

## Seguimiento del flujo

- Archivar antes que `generador-copilot` e `informe-web`, con `main` actualizado. Al archivar, `openspec/specs/salidas-guardadas/spec.md` recoge los cuatro requisitos nuevos.
