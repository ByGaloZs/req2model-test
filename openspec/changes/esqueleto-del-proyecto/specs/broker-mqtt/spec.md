# Delta de especificación

## Purpose

Proporciona el bróker MQTT por el que se comunican las pruebas generadas y los dispositivos simulados, con autenticación por usuario y contraseña y control de acceso por temas, sin TLS.

## ADDED Requirements

### Requirement: Conexión autenticada
El bróker DEBE (MUST) aceptar conexiones MQTT en el puerto 1883 solo de clientes que presenten un usuario y una contraseña válidos.

#### Scenario: Cliente con credenciales válidas
- **WHEN** un cliente se conecta al puerto 1883 con el usuario y la contraseña de prueba configurados
- **THEN** el bróker acepta la conexión

#### Scenario: Cliente sin credenciales
- **WHEN** un cliente se conecta al puerto 1883 sin usuario ni contraseña
- **THEN** el bróker rechaza la conexión

#### Scenario: Contraseña incorrecta
- **WHEN** un cliente se conecta con un usuario existente y una contraseña incorrecta
- **THEN** el bróker rechaza la conexión

### Requirement: Control de acceso por temas
El bróker DEBE (MUST) aplicar una lista de control de acceso (ACL) que limita a qué temas puede publicar y suscribirse cada usuario; lo que no está permitido explícitamente queda denegado.

#### Scenario: Publicación en un tema permitido
- **WHEN** el usuario de prueba publica en un tema que su ACL le permite
- **THEN** los suscriptores autorizados de ese tema reciben el mensaje

#### Scenario: Publicación en un tema no permitido
- **WHEN** el usuario de prueba publica en un tema que su ACL no le permite
- **THEN** ningún suscriptor de ese tema recibe el mensaje

### Requirement: Credenciales configurables y fuera del repositorio
El usuario y la contraseña del bróker DEBEN (MUST) configurarse mediante variables de entorno; el repositorio solo DEBE (MUST) contener valores de prueba en `.env.example` y NO DEBE (MUST NOT) contener archivos `.env` ni archivos de contraseñas generados.

#### Scenario: Cambio de credenciales
- **WHEN** se define otro usuario y otra contraseña en `.env` y se reinicia el sistema
- **THEN** el bróker acepta las nuevas credenciales y rechaza las de prueba por defecto

### Requirement: Sin TLS
El bróker NO DEBE (MUST NOT) exigir TLS: las conexiones se hacen en texto plano dentro del entorno de Docker Compose.

#### Scenario: Conexión en texto plano
- **WHEN** un cliente con credenciales válidas se conecta sin TLS al puerto 1883
- **THEN** el bróker acepta la conexión
