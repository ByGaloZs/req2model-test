# Tareas

## 1. Contrato

- [ ] 1.1 Revisar la propuesta con B y D; verificar con la aprobación de la PR.
- [x] 1.2 Actualizar `salidas/README.md`; verificar que coincide con la spec modificada.

## 2. Ejecución

- [x] 2.1 Leer en `plugin.py` todos los marcadores `verifica` de cada prueba y guardar una entrada por requisito válido, sin repetidos; verificar con pytest (dos marcadores, marcador repetido, uno válido y otro no) y que las pruebas existentes siguen pasando.

## 3. Corrida afectada

- [x] 3.1 Repetir `python -m req2model.evaluacion ejecutar --corrida 20261207-1751-enchufe-referencia-1 --rehacer` con el bróker y los simuladores; verificar que en `informe.json` REQ-003 y REQ-020 dan `cumple` con `test_cliente_anonimo_no_puede_conectarse` y la cobertura con prueba es 15 de 21.

## Seguimiento del flujo

- Archivar tras fusionar, con `main` actualizado. Al archivar, `openspec/specs/salidas-guardadas/spec.md` recoge el requisito modificado.
