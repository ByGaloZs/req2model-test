# integracion-continua Specification

## Purpose

Comprueba automáticamente en cada push y pull request que el backend pasa sus pruebas, que la web compila y que el sistema completo arranca con un solo comando.

## Requirements

### Requirement: Ejecución en cada cambio
El CI DEBE (MUST) ejecutarse en cada push a `main` y en cada pull request contra `main`.

#### Scenario: Apertura de una pull request
- **WHEN** se abre o actualiza una pull request contra `main`
- **THEN** el CI se ejecuta y su resultado aparece en la pull request

### Requirement: Pruebas del backend
El CI DEBE (MUST) ejecutar las pruebas automatizadas del backend y fallar si alguna falla.

#### Scenario: Prueba del backend rota
- **WHEN** un cambio hace fallar una prueba del backend
- **THEN** el CI termina en estado fallido

### Requirement: Compilación de la web
El CI DEBE (MUST) compilar la web para producción y fallar si la compilación falla.

#### Scenario: Error de compilación en la web
- **WHEN** un cambio introduce un error que impide compilar la web
- **THEN** el CI termina en estado fallido

### Requirement: Prueba de humo del sistema completo
El CI DEBE (MUST) levantar el sistema con el mismo comando único que usa el equipo y comprobar que el backend responde a su salud, que la web responde y que el bróker rechaza una conexión sin credenciales y acepta una con las credenciales de prueba.

#### Scenario: Sistema que no arranca
- **WHEN** un cambio impide que algún servicio llegue a estar sano
- **THEN** el CI termina en estado fallido y muestra los registros de los servicios

#### Scenario: Bróker sin autenticación
- **WHEN** un cambio hace que el bróker acepte conexiones sin credenciales
- **THEN** el CI termina en estado fallido

### Requirement: Sin secretos en el CI
El CI NO DEBE (MUST NOT) necesitar secretos del repositorio ni credenciales de Copilot para pasar.

#### Scenario: Pull request desde un fork
- **WHEN** el CI se ejecuta en una pull request desde un fork, sin acceso a secretos
- **THEN** todas las comprobaciones se pueden ejecutar y pasar
