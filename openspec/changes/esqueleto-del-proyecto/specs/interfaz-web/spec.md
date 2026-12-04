# Delta de especificación

## Purpose

Ofrece la aplicación web con la que una persona sube los requisitos, revisa el modelo y las pruebas generadas y consulta el informe de verificación.

## ADDED Requirements

### Requirement: Tres pantallas navegables
La web DEBE (MUST) ofrecer tres pantallas, accesibles desde una navegación común: "Subir requisitos" en `/`, "Resultado" en `/resultado` e "Informe" en `/informe`.

#### Scenario: Navegación entre pantallas
- **WHEN** una persona abre la web y pulsa cada enlace de la navegación
- **THEN** se muestra la pantalla correspondiente con su título y la URL cambia a su ruta

#### Scenario: Acceso directo por URL
- **WHEN** una persona abre directamente `http://localhost:5173/informe`
- **THEN** se muestra la pantalla "Informe"

### Requirement: Estado del backend visible
La web DEBE (MUST) mostrar en todas las pantallas si el backend responde, consultando su comprobación de salud a través de la propia web, sin que el navegador tenga que conocer la dirección del backend.

#### Scenario: Backend disponible
- **WHEN** el backend responde a la comprobación de salud
- **THEN** la web indica "Backend: conectado" junto a la versión del backend

#### Scenario: Backend no disponible
- **WHEN** el backend no responde
- **THEN** la web indica "Backend: sin conexión" y las pantallas se siguen mostrando
