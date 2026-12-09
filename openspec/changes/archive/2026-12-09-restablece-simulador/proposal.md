# Propuesta: restablecer el simulador entre pruebas

**Responsable:** A, Mario Padilla, con el acuerdo de C (Javier Lopez, simulador) y D (Matteo Davidhi, ejecución), cuyas carpetas toca. **Revisan:** los cuatro, porque modifica el contrato (`contrato-enchufe`).

## Por qué

Las pruebas de una corrida se ejecutan una detrás de otra contra el mismo simulador, y nada lo devuelve a su estado inicial entre una y otra. En la primera corrida real de la herramienta (`20261207-1718-enchufe-herramienta-1`), `test_VER_010` cambia `TelePeriod` a 30 s y la prueba siguiente, `test_VER_011`, espera `tele/enchufe/STATE` 12 s y no llega: REQ-011 sale *falla* con el simulador correcto. Lo mismo pasa con el estado del relé o con la conexión después de una prueba de última voluntad.

El veredicto de una prueba no puede depender de qué prueba se ejecutó antes: falsea las dos métricas de la hipótesis y afecta igual a la herramienta y a la referencia.

**Objetivo específico:** OE3 (ejecución contra el dispositivo simulado). Es condición para que las métricas de OE4 midan las pruebas y no el orden en que se ejecutan.

## Qué cambia

- **`contrato-enchufe`:** el tema de control `sim/enchufe/control` acepta además `restablecer`, que devuelve el simulador al estado de arranque (relé apagado y `TelePeriod` de 10 s, contando el periodo desde ese momento) sin desconectarse ni publicar nada.
- **Simulador (`simuladores/enchufe/`):** implementa `restablecer`.
- **Ejecución (`backend/src/req2model/ejecucion/`):** antes de cada prueba espera a que el simulador esté conectado (`Online` en `tele/enchufe/LWT`), publica `restablecer` y confirma con una consulta vacía de `TelePeriod` que lo ha procesado (no con la de `POWER`, porque el error inyectado E06 convierte esa consulta en `TOGGLE`). Lo hace el plugin de pytest de la ejecución, así que vale igual para las pruebas de la herramienta y para las de la referencia. Se activa con `REQ2MODEL_RESTABLECER=1`, que pone el comando único en `docker-compose.yml`, o con `--restablecer` en `python -m req2model.ejecucion`; sin ellos la ejecución no cambia, y las pruebas unitarias de la ejecución siguen sin necesitar bróker.

- **Cerradura (ampliación del 8-12):** la ejecución restablece el simulador del dispositivo de la corrida, según su `meta.json`. El simulador de la cerradura ya atiende `restablecer` en `sim/cerradura/control`: vuelve a bloqueada y publica `LOCKED` en `cerradura/state`, y ningún error inyectado lo cambia. Como la cerradura no tiene consultas, la ejecución publica `restablecer` dos veces y espera dos `LOCKED`: un estado final de una orden anterior puede llegar justo antes del primero, pero el segundo solo llega si el primero ya se procesó. Sin esto, la ejecución de la cerradura (cambio `cerradura-evaluacion`) restablecería el enchufe y no la cerradura, y el veredicto dependería del orden de las pruebas.

`restablecer` es del banco de pruebas, como `desconectar`: no se añade a `entradas/enchufe/contexto.md` ni lo usan las pruebas generadas, para no cambiar lo que recibe la IA.

## Capacidades

### Capacidades nuevas

Ninguna.

### Capacidades modificadas

- `contrato-enchufe`: requisito nuevo "Restablecer el banco de pruebas".
- `ejecucion-pruebas` (de `informe-web`, todavía sin archivar): requisito nuevo "Estado inicial de cada prueba".

## Fuera de alcance

- Cambiar las pruebas generadas, las plantillas o los prompts.
- La ACL del bróker: el usuario `pruebas` ya escribe en `sim/enchufe/control` y `sim/cerradura/control`, y `restablecer` no publica en ningún tema nuevo.
- El simulador de la cerradura: su `restablecer` ya existe (`simuladores/cerradura/README.md`, cambio `cerradura-evaluacion`).

## Dependencias

- Se archiva después de `informe-web` (crea `ejecucion-pruebas`) y de `simulador-enchufe`.
