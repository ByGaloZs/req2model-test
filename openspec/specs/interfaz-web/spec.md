# interfaz-web Specification

## Purpose

Ofrece la aplicación web con la que una persona sube los requisitos, revisa el modelo y las pruebas generadas y consulta el informe de verificación.

## Requirements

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

### Requirement: Pantalla Subir requisitos
La pantalla "Subir requisitos" DEBE (MUST) listar los dispositivos de `entradas/` y las corridas guardadas de cada uno, y permitir lanzar el flujo sobre una corrida guardada mostrando su progreso.

#### Scenario: Lanzar una corrida guardada
- **WHEN** la persona elige una corrida del enchufe y pulsa "Ejecutar"
- **THEN** la web muestra el progreso y, al terminar, enlaza a su resultado y su informe

### Requirement: Pantalla Resultado
La pantalla "Resultado" DEBE (MUST) mostrar de una corrida su modelo SysML v2, sus pruebas pytest y el estado de la validación (válida o no, número de intentos y errores de cada intento).

#### Scenario: Corrida que necesitó correcciones
- **WHEN** se abre el resultado de una corrida con `"intentos": 2`
- **THEN** se ven los errores del primer intento y que el segundo fue válido

### Requirement: Pantalla Informe
La pantalla "Informe" DEBE (MUST) mostrar una tabla con cada requisito, su veredicto (cumple, falla, sin prueba), enlaces a su elemento del modelo y a su prueba, y las métricas de cobertura de la corrida.

#### Scenario: Enlace a la prueba
- **WHEN** la persona pulsa el enlace de la prueba de REQ-001
- **THEN** la web muestra la función `test_VER_001` dentro de las pruebas de la corrida
