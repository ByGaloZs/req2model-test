# Delta de especificación

## MODIFIED Requirements

### Requirement: Tres pantallas navegables
La web DEBE (MUST) ofrecer cuatro pantallas, accesibles desde una navegación común y en este orden: "Subir requisitos" en `/`, "Resultado" en `/resultado`, "Prompts" en `/prompts` e "Informe" en `/informe`.

#### Scenario: Navegación entre pantallas
- **WHEN** una persona abre la web y pulsa cada enlace de la navegación
- **THEN** se muestra la pantalla correspondiente con su título y la URL cambia a su ruta

#### Scenario: Acceso directo por URL
- **WHEN** una persona abre directamente `http://localhost:5173/informe`
- **THEN** se muestra la pantalla "Informe"

## ADDED Requirements

### Requirement: Pantalla Prompts
La pantalla "Prompts" DEBE (MUST) mostrar, para la corrida elegida, los mensajes enviados al LLM en orden, numerados y con su tipo, y las respuestas del LLM de cada mensaje, plegadas. Cada corrida de "Subir requisitos" DEBE (MUST) enlazar a sus prompts, aunque no se haya ejecutado.

#### Scenario: Corrida que necesitó correcciones
- **WHEN** se abren los prompts de una corrida con un mensaje de corrección
- **THEN** se ven el prompt de sistema, el del usuario y la corrección, en ese orden, y cada uno puede desplegar su respuesta
