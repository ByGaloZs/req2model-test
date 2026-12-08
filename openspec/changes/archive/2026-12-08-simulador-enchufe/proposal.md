# Propuesta: simulador del enchufe

**Responsable:** C, Javier Lopez.

## Por qué

Las pruebas generadas necesitan un dispositivo contra el que ejecutarse, y la hipótesis se mide con errores inyectados en ese dispositivo. El simulador reproduce el comportamiento MQTT documentado de Tasmota, no uno hecho a medida de las pruebas, y los requisitos del enchufe salen de fuentes públicas.

**Objetivo específico:** OE3 (dispositivo simulado y bróker). Los requisitos y los errores inyectados son la base de OE4.

## Qué cambia

- `simuladores/enchufe/`: simulador en Python (paho-mqtt) que cumple `contrato-enchufe`, con su Dockerfile, sus pruebas y los errores inyectados `E01`…`E0N` (entre 5 y 10) documentados en `simuladores/enchufe/errores.md`.
- `broker/`: usuarios `enchufe` y `pruebas` en el `entrypoint` y en `acl.plantilla`, según el contrato.
- `docker-compose.yml`: servicio `enchufe` que espera al bróker sano, y las variables de contraseña nuevas en `.env.example`.
- `entradas/enchufe/requisitos.json` y `contexto.md`: unos 20 requisitos (funcionales de la documentación MQTT de Tasmota y de seguridad de ETSI EN 303 645), cada uno con su fuente.
- Un trabajo de CI que ejecuta las pruebas del simulador contra el bróker.

## Capacidades

### Capacidades nuevas

- `simulador-enchufe`: comportamiento del simulador, despliegue y errores inyectados.
- `requisitos-enchufe`: conjunto de requisitos del enchufe y su trazabilidad a las fuentes.

### Capacidades modificadas

Ninguna. Los usuarios y la ACL nuevos están definidos en `contrato-enchufe`; la spec `broker-mqtt` no cambia.

## Fuera de alcance

- La cerradura de Home Assistant y cualquier otro dispositivo.
- Energía, consumo o sensores del enchufe (no observables en el alcance).
- Escribir pruebas del enchufe a mano para la evaluación.

## Dependencias

- **Contrato (`contrato-descripcion`):** `contrato-enchufe` (temas, mensajes, usuarios, ACL, tema de control y `ENCHUFE_ERRORES`) y `entrada-requisitos` (formato de `requisitos.json`).
- **Dependencia adicional, explícita:** este cambio y `informe-web` modifican los dos `docker-compose.yml` y `.github/workflows/ci.yml`. Para evitar conflictos, aquí solo se añade el servicio `enchufe` y el trabajo `simuladores`; `informe-web` hace un rebase sobre `main` cuando este cambio esté archivado.

## Impacto

- **Código:** `simuladores/enchufe/`, `broker/entrypoint.sh`, `broker/acl.plantilla`, `docker-compose.yml`, `.env.example`, `.github/workflows/ci.yml`.
- **Datos:** `entradas/enchufe/` (amplía los 4 requisitos del contrato a unos 20).
