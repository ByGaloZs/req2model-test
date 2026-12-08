# simulador-enchufe Specification

## Purpose

Proporciona el enchufe simulado contra el que se ejecutan las pruebas generadas: reproduce el comportamiento MQTT documentado de Tasmota según `contrato-enchufe` y permite activar errores inyectados para medir la detección.

## Requirements

### Requirement: Cumplimiento del contrato
El simulador DEBE (MUST) cumplir todos los requisitos de `contrato-enchufe` cuando arranca sin `ENCHUFE_ERRORES`.

#### Scenario: Ejemplo del contrato
- **WHEN** se ejecutan contra el simulador correcto las pruebas generadas desde `ejemplos/enchufe.descripcion.json`
- **THEN** todas pasan

### Requirement: Servicio en el comando único
El simulador DEBE (MUST) levantarse como servicio `enchufe` de `docker-compose.yml`, conectado al bróker con el usuario `enchufe`, con comprobación de salud y esperando a que el bróker esté sano.

#### Scenario: Arranque del sistema
- **WHEN** se ejecuta `docker compose up --build --wait`
- **THEN** el servicio `enchufe` queda sano y `tele/enchufe/LWT` tiene `Online` retenido

### Requirement: Errores inyectados documentados
El simulador DEBE (MUST) ofrecer entre 5 y 10 errores inyectados, cada uno documentado en `simuladores/enchufe/errores.md` con su identificador, el requisito que incumple y el comportamiento erróneo, y cada error DEBE (MUST) cambiar solo ese comportamiento.

#### Scenario: Error de retardo
- **WHEN** el simulador arranca con el error que retrasa la confirmación de `POWER` 2 segundos
- **THEN** la confirmación llega 2 segundos después y el resto del comportamiento es el del simulador correcto

### Requirement: Errores no visibles para la herramienta
Los errores inyectados NO DEBEN (MUST NOT) aparecer en `entradas/`, en el contexto que recibe la IA ni en los nombres de temas o mensajes.

#### Scenario: Revisión del contexto
- **WHEN** se busca `ENCHUFE_ERRORES` o `E0` en `entradas/enchufe/`
- **THEN** no aparece
