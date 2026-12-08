# Dispositivos simulados

Aquí irán los dispositivos simulados en Python contra los que se ejecutan las pruebas generadas. Son un banco de pruebas, no el producto.

- **Enchufe inteligente** (caso principal, según la documentación MQTT de Tasmota y los requisitos de seguridad de ETSI EN 303 645): [`enchufe/`](enchufe/README.md), con su servicio en `docker-compose.yml` y sus usuarios y temas en la ACL del bróker (`broker/acl.plantilla`). Cambio OpenSpec `simulador-enchufe`.
- **Cerradura** (caso de evaluación, integración MQTT Lock de Home Assistant): [`cerradura/`](cerradura/README.md), con su servicio en el perfil `evaluacion` de `docker-compose.yml` y sus usuarios y temas en la ACL del bróker. Cambio OpenSpec `cerradura-evaluacion`; no se usa durante el desarrollo de la herramienta.

La estructura del repositorio está en el [ADR 0001](../docs/adr/0001-estructura-del-repositorio.md).
