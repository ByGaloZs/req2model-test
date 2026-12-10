# simulador-cerradura Specification

## Purpose

Proporciona la cerradura simulada contra la que se ejecutan las pruebas generadas en el análisis de generalización: reproduce el comportamiento MQTT documentado de Home Assistant y permite activar errores inyectados.

## Requirements

### Requirement: Comportamiento documentado
El simulador DEBE (MUST) reproducir los temas de órdenes, estado y disponibilidad, y sus cargas útiles, según la documentación MQTT Lock de Home Assistant, documentados en `entradas/cerradura/contexto.md` con el enlace a la sección de origen.

#### Scenario: Orden de bloqueo
- **WHEN** el usuario de pruebas publica la orden de bloqueo documentada en el tema de órdenes
- **THEN** el simulador publica el estado de bloqueada documentado en el tema de estado

### Requirement: Servicio fuera del comando único
El simulador DEBE (MUST) levantarse como servicio `cerradura` del perfil `evaluacion` de `docker-compose.yml`, de modo que `docker compose up --build` sin perfil no cambie.

#### Scenario: Comando único
- **WHEN** se ejecuta `docker compose up --build` sin perfiles
- **THEN** no arranca el servicio `cerradura`

### Requirement: Errores inyectados de la cerradura
El simulador DEBE (MUST) ofrecer entre 3 y 6 errores activables con `CERRADURA_ERRORES`, documentados en `simuladores/cerradura/errores.md`, sin que aparezcan en `entradas/cerradura/`.

#### Scenario: Error activado
- **WHEN** el simulador arranca con `CERRADURA_ERRORES=E01`
- **THEN** se comporta como el correcto salvo en el fallo descrito para `E01`
