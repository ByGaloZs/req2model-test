# Propuesta: contrato de la descripción estructurada

## Por qué

Cuatro personas van a construir a la vez el generador, el validador y la transformación, el simulador y el informe. Solo pueden trabajar sin esperarse si antes fijan por escrito lo que se pasan unas a otras: la descripción en JSON que produce la IA, los temas MQTT del enchufe simulado, el formato de los requisitos de entrada y cómo se guardan las salidas. Este cambio fija ese contrato y es el único del que dependen los demás. Lo revisan los cuatro antes de aplicarlo.

**Objetivo específico:** OE2 (diseño de la arquitectura: esquema de la descripción estructurada y vocabulario de pasos). El criterio de OE2 "el esquema valida los requisitos del enchufe" se cumple con el ejemplo a mano.

## Qué cambia

- `schemas/descripcion.schema.json`: JSON Schema (draft 2020-12) de la descripción, con partes, temas, mensajes, estados, requisitos (con la marca `sin_prueba`) y verificaciones como secuencias de pasos del vocabulario cerrado de `AGENTS.md`. El borrador para revisar está en `borradores/descripcion.schema.json` de este cambio.
- `ejemplos/enchufe.descripcion.json`: ejemplo hecho a mano con 4 requisitos del enchufe (3 con verificación y 1 marcado `sin_prueba`), válido contra el schema. Borrador en `borradores/enchufe.descripcion.json`.
- Las reglas de coherencia que el schema no puede expresar (referencias, un requisito sin verificación debe llevar `sin_prueba`, etc.) y el formato de los errores de validación que vuelven a la IA.
- El formato de entrada de la herramienta: requisitos con identificador y fuente, y contexto del dispositivo.
- El contrato MQTT del enchufe simulado: temas, cargas útiles, usuarios, ACL y el tema de control del banco de pruebas.
- El formato de las salidas guardadas en `salidas/<corrida>/`.
- Una prueba automatizada que valida el ejemplo contra el schema en CI.
- ADR 0002 con la decisión del contrato y las carpetas nuevas de datos (`schemas/`, `ejemplos/`, `entradas/`, `salidas/`).

## Capacidades

### Capacidades nuevas

- `descripcion-estructurada`: formato de la descripción en JSON, vocabulario de pasos, reglas de coherencia y formato de los errores de validación.
- `entrada-requisitos`: formato de los requisitos y del contexto del dispositivo que recibe la herramienta.
- `contrato-enchufe`: interfaz MQTT del enchufe simulado (temas, mensajes, usuarios, ACL y control del banco de pruebas).
- `salidas-guardadas`: estructura y contenido de `salidas/<corrida>/`.

### Capacidades modificadas

Ninguna.

## Fuera de alcance

- Implementar el validador, las plantillas, el generador, el simulador o el informe: cada uno tiene su cambio.
- Los ~20 requisitos del enchufe: los escribe `simulador-enchufe` siguiendo `entrada-requisitos`.
- La cerradura de Home Assistant: no se usa ni como ejemplo.
- TLS, ReqIF y protocolos distintos de MQTT.

## Dependencias

Ninguna: es el contrato del que dependen los demás cambios.

## Impacto

- **Archivos nuevos:** `schemas/descripcion.schema.json`, `ejemplos/enchufe.descripcion.json`, `docs/adr/0002-contrato-descripcion.md`, `backend/tests/test_contrato.py`.
- **Dependencias:** `jsonschema` (versión exacta) en el extra `dev` del backend y regeneración de `requirements.lock`.
- **Arquitectura:** añade carpetas de datos en la raíz; se documenta en el ADR 0002.
- **Equipo:** cualquier cambio posterior del contrato exige una nueva versión del schema y avisar a los cuatro.
