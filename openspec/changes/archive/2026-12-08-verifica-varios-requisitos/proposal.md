# Propuesta: una prueba que verifica varios requisitos

**Responsable:** A, Mario Padilla. **Revisan:** B (métricas de `evaluacion`) y D (`informe-web`, dueño del plugin de ejecución).

## Por qué

El plugin de ejecución (`backend/src/req2model/ejecucion/plugin.py`) lee el requisito de cada prueba con `get_closest_marker("verifica")`, que devuelve un solo marcador. Cuando una prueba lleva dos, uno se pierde y el informe deja ese requisito como `sin_prueba`.

Ocurre en la corrida `20261207-1751-enchufe-referencia-1`: `test_cliente_anonimo_no_puede_conectarse` lleva `verifica("REQ-003")` y `verifica("REQ-020")`, y `informe.json` da REQ-003 como `sin_prueba` (14 de 21 requisitos con prueba en lugar de 15). Baja la cobertura de la referencia y perjudica a la referencia en la comparación. Es la única prueba con varios marcadores en las corridas del enchufe.

**Objetivo específico:** OE4 (evaluación): la cobertura de las dos ramas tiene que medirse igual.

## Qué cambia

- `resultados/<variante>.json` guarda **una entrada por cada requisito** que verifica la prueba, todas con el mismo `prueba` y `resultado`. Los marcadores repetidos cuentan una vez y los que no tienen la forma `REQ-NNN` se ignoran; si no queda ninguno válido, la prueba se guarda con `"verifica": null`, como hasta ahora.
- `verifica` sigue siendo `REQ-NNN` o `null`: no cambian `informe.py`, la evaluación ni la web.
- `salidas/README.md` lo indica.
- Se repite la ejecución de `20261207-1751-enchufe-referencia-1` (todas las variantes) para rehacer sus resultados e `informe.json`.

## Capacidades

### Capacidades nuevas

Ninguna.

### Capacidades modificadas

- `salidas-guardadas`: el requisito "Resultados de ejecución" dice cómo se guarda una prueba con varios requisitos.

## Fuera de alcance

- Un solo marcador con varios argumentos (`verifica("REQ-001", "REQ-002")`) sigue sin ser válido y se guarda con `null`.
- La spec `ejecucion-pruebas` está todavía en el cambio `informe-web`; su requisito "Trazabilidad desde el marcador" sigue siendo cierto con este cambio.

## Impacto

- **Código:** `plugin.py` y sus pruebas en `backend/tests/test_ejecucion.py`.
- **Salidas:** `salidas/20261207-1751-enchufe-referencia-1/resultados/` e `informe.json`.
- **Equipo:** el resumen de `evaluacion ejecutar` cuenta entradas, no pruebas; las métricas que cuenten pruebas desde `resultados/` deben contar nombres distintos (B). Los CSV de las revisiones no cambian: salen de los marcadores del código.
