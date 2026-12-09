# despliegue Specification

## Purpose

Permite levantar el sistema completo (web, backend y bróker MQTT) en cualquier máquina con Docker usando un solo comando, de forma reproducible y sin credenciales de Copilot.

## Requirements

### Requirement: Arranque con un solo comando
El sistema DEBE (MUST) poder levantarse completo, con los servicios web, backend y broker, ejecutando un único comando desde la raíz del repositorio, sin pasos manuales previos más allá de tener Docker instalado.

#### Scenario: Arranque en una máquina limpia
- **WHEN** una persona clona el repositorio y ejecuta `docker compose up --build` en la raíz
- **THEN** los servicios `web`, `backend` y `broker` quedan en ejecución
- **AND** la web es accesible en `http://localhost:5173` y el backend en `http://localhost:8000`

#### Scenario: Arranque sin archivo .env
- **WHEN** el repositorio no contiene un archivo `.env`
- **THEN** el sistema arranca igualmente con los valores de prueba por defecto documentados en `.env.example`

### Requirement: Funcionamiento sin credenciales de Copilot
El arranque del sistema NO DEBE (MUST NOT) requerir credenciales ni tokens de GitHub Copilot ni de ningún otro servicio externo.

#### Scenario: Arranque sin token de Copilot
- **WHEN** el sistema se levanta en una máquina sin ninguna variable de entorno de GitHub ni de Copilot
- **THEN** todos los servicios arrancan y responden a sus comprobaciones de salud

### Requirement: Versiones fijadas
Todas las imágenes de contenedor y todas las dependencias de Python y de Node DEBEN (MUST) declararse con una versión exacta, de modo que dos construcciones del mismo commit usen las mismas versiones.

#### Scenario: Imagen sin versión
- **WHEN** se revisan `docker-compose.yml` y los Dockerfile del repositorio
- **THEN** ninguna imagen usa la etiqueta `latest` ni una etiqueta sin versión

#### Scenario: Dependencias de Node reproducibles
- **WHEN** se construye la imagen de la web
- **THEN** las dependencias se instalan desde el archivo de bloqueo con `npm ci`

### Requirement: Espera a servicios sanos
Cada servicio DEBE (MUST) declarar una comprobación de salud, y los servicios que dependen de otro DEBEN (MUST) esperar a que ese otro esté sano antes de arrancar.

#### Scenario: Backend espera al bróker
- **WHEN** se levanta el sistema
- **THEN** el servicio `backend` no arranca hasta que el servicio `broker` informa de que está sano

### Requirement: Flujo con el comando único
`docker compose up --build` DEBE (MUST), además de levantar los servicios, transformar, ejecutar contra la variante `correcto` e informar las corridas guardadas de la rama herramienta que no tengan `informe.json`, sin credenciales de Copilot.

#### Scenario: Clon nuevo
- **WHEN** se clona el repositorio y se ejecuta `docker compose up --build`
- **THEN** al terminar el servicio `flujo`, la web muestra el informe de al menos una corrida del enchufe
