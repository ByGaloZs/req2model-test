# interfaz-web Specification

## Purpose

Ofrece la aplicación web con la que una persona sube los requisitos, revisa el modelo y las pruebas generadas y consulta el informe de verificación.

## Requirements

### Requirement: Tres pantallas navegables
La web DEBE (MUST) ofrecer cuatro pantallas, accesibles desde una navegación común y en este orden: "Subir requisitos" en `/`, "Resultado" en `/resultado`, "Prompts" en `/prompts` e "Informe" en `/informe`.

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

### Requirement: Demo en Subir requisitos
La pantalla "Subir requisitos" DEBE (MUST) mostrar al principio un bloque "Demo" con las corridas de `demo/`, un botón "Generar" para la herramienta y otro para la IA directa (desactivados, con el motivo, si la generación no está disponible), el tiempo de la generación en curso y un botón "Reiniciar demo". Las corridas de la demo DEBEN (MUST) poder ejecutarse y verse en "Resultado", "Prompts" e "Informe" como las demás.

#### Scenario: Generar con la herramienta
- **WHEN** la generación está disponible y se pulsa "Generar" de la herramienta
- **THEN** se ve que está generando y, al terminar, la corrida nueva aparece en el bloque "Demo" como "Sin ejecutar"

#### Scenario: Sin token
- **WHEN** la generación no está disponible
- **THEN** los botones "Generar" están desactivados y se explica cómo activarla, y las corridas que ya hay en la demo se pueden ejecutar

### Requirement: Pantalla Prompts
La pantalla "Prompts" DEBE (MUST) mostrar, para la corrida elegida, los mensajes enviados al LLM en orden, numerados y con su tipo, y las respuestas del LLM de cada mensaje, plegadas. Cada corrida de "Subir requisitos" DEBE (MUST) enlazar a sus prompts, aunque no se haya ejecutado.

#### Scenario: Corrida que necesitó correcciones
- **WHEN** se abren los prompts de una corrida con un mensaje de corrección
- **THEN** se ven el prompt de sistema, el del usuario y la corrección, en ese orden, y cada uno puede desplegar su respuesta

### Requirement: Errores inyectados en el informe
La pantalla "Informe" DEBE (MUST) mostrar, para la corrida elegida, cada error inyectado, el requisito que rompe, si la corrida lo detecta y con qué pruebas, y cuántos detecta de los ejecutados.

#### Scenario: Corrida evaluada
- **WHEN** se abre el informe de una corrida con `resultados/E01.json` … `E10.json`
- **THEN** se ve cada error como "Detectado" o "No detectado" y el total de detectados

### Requirement: Probar la demo con el enchufe con error
El bloque "Demo" DEBE (MUST) indicar qué error tiene el enchufe de la demo y ofrecer en cada corrida "Ejecutar con <error>", activo solo cuando ya se ha ejecutado contra el enchufe correcto. Al terminar, la fila DEBE (MUST) indicar si la corrida detectó el error.

#### Scenario: Herramienta y referencia contra E03
- **WHEN** se ejecutan con E03 una corrida de la herramienta y otra de la IA directa
- **THEN** cada fila indica si detectó E03, y su informe lo muestra en "Errores inyectados"
