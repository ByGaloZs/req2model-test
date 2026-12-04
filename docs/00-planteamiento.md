# req2model-test

## Nombre del repositorio

| Candidato | |
|---|---|
| 1. `req2model-test` | **Elegido** |
| 2. `mqtt-req-verifier` | |
| 3. `reqs-to-sysml-tests` | |

Elegimos `req2model-test` porque es corto, dice que se parte de requisitos y se obtienen modelo y pruebas, y no ata el nombre a MQTT ni a IoT.

## Planteamiento del problema

### Área

Ingeniería de sistemas basada en modelos (MBSE) y verificación y validación (V&V) de requisitos, en el marco de la ingeniería digital.

### Tema

Herramienta web con IA generativa que, a partir de requisitos en texto de dispositivos IoT sobre MQTT, genera elementos de un modelo lógico SysML v2 y casos de prueba ejecutables, con trazabilidad requisito-modelo-prueba.

### Síntoma

Derivar a mano el modelo y las pruebas de un conjunto de requisitos es lento, y suele dejar requisitos sin prueba o pruebas que no se sabe a qué requisito corresponden. Un ingeniero lo nota al preparar una verificación o una auditoría.

### Causa

El paso requisito (texto) → modelo → prueba no está automatizado ni enlazado formalmente. Los requisitos son texto sin estructura y las relaciones se mantienen a mano (hojas de cálculo, documentos), sin validación automática, por lo que se desactualizan y no se detectan huecos.

Cuando se recurre a la IA generativa para acelerarlo, lo habitual es pedirle directamente el resultado final (modelo o código), sin una representación intermedia completa que se pueda validar antes de usarla, así que los errores y los huecos de trazabilidad siguen pasando sin detectar.

### Importancia de resolver el problema

Un requisito sin prueba es un requisito del que no se sabe si el sistema lo cumple. En dispositivos IoT con requisitos de seguridad, un hueco así puede dejar sin verificar una protección. Hoy la forma de detectarlo es revisar a mano la correspondencia entre requisitos, modelo y pruebas.

### Consecuencias de no resolverlo

La verificación sigue dependiendo de un trabajo manual lento. Los huecos de cobertura se descubren tarde (en una auditoría o tras un fallo), y los enlaces entre requisito, modelo y prueba se desactualizan cuando cambian los requisitos.

### Beneficios de resolverlo

Menos trabajo manual para obtener el primer modelo y el primer conjunto de pruebas. Una cobertura medible por requisito, trazabilidad generada de forma automática y un resultado repetible, porque la decisión de pasa o falla depende de ejecutar las pruebas y no de la IA.

### Hipótesis

> **Si** el modelo SysML v2 y las pruebas se generan a partir de una descripción estructurada intermedia, producida por IA y validada y transformada sin IA,
> **entonces** el porcentaje de requisitos verificados por una prueba correcta y el porcentaje de errores inyectados detectados son al menos **15 puntos porcentuales mayores**,
> **respecto a** usar la misma IA directamente con un prompt simple para los mismos requisitos.

**Qué significa "puntos porcentuales".** Es la diferencia directa entre los dos porcentajes. Por ejemplo, si la IA directa genera pruebas correctas para el 55 % de los requisitos y la herramienta para el 70 %, la mejora es de 15 puntos (70 − 55). No es lo mismo que "un 15 % más", que partiendo de 55 % sería solo un 63 %.

**Por qué es falsable.** La IA directa podría igualar o superar a la herramienta, y en ese caso la hipótesis se rechaza.

## Resumen

Derivar a mano el modelo y las pruebas de un conjunto de requisitos es lento y deja huecos de cobertura. Proponemos **req2model-test**, una herramienta web que recibe requisitos de dispositivos IoT sobre MQTT y usa un modelo de lenguaje, a través del Copilot SDK, para generar una descripción estructurada del sistema. Esa descripción se valida de forma determinista y se transforma, sin IA, en un modelo SysML v2 y en pruebas pytest con trazabilidad requisito-modelo-prueba. Las pruebas se ejecutan contra dispositivos simulados, de modo que la decisión de pasa o falla no la toma la IA. La hipótesis es que este enfoque mejora en al menos 15 puntos porcentuales las pruebas correctas y la detección de errores inyectados frente a usar la misma IA directamente. Se evaluará con un enchufe inteligente basado en la documentación de Tasmota y con una cerradura basada en el contrato MQTT de Home Assistant, que no se usará durante el desarrollo.

## Introducción

Este trabajo se sitúa en la ingeniería de sistemas basada en modelos y en la verificación y validación de requisitos, dentro de la ingeniería digital **(ÁREA)**. En la práctica, cuando un equipo recibe los requisitos de un sistema en texto, deriva a mano el modelo y las pruebas que deben comprobarlos. Es un trabajo lento que suele dejar requisitos sin prueba o pruebas cuyo requisito de origen se desconoce, algo que un ingeniero nota en cuanto prepara una verificación o una auditoría **(SÍNTOMA)**. La razón es que el paso de requisito en texto a modelo y a prueba no está automatizado ni enlazado formalmente: los requisitos son texto sin estructura y las relaciones se mantienen a mano, sin validación automática, por lo que se desactualizan y los huecos no se detectan. Y cuando se recurre a la IA generativa para acelerarlo, lo habitual es pedirle directamente el resultado final, sin una representación intermedia completa que se pueda validar antes de usarla **(CAUSA)**.

Para atacar esa causa, nuestro objetivo es desarrollar una herramienta web que genere con IA un modelo SysML v2 y pruebas ejecutables a partir de requisitos de dispositivos IoT sobre MQTT, con trazabilidad automática **(OBJETIVO)**. Planteamos que, si el modelo y las pruebas se derivan de una descripción estructurada intermedia, validada y transformada sin IA, el porcentaje de requisitos verificados por una prueba correcta y el de errores inyectados detectados serán al menos 15 puntos porcentuales mayores que usando la misma IA directamente **(HIPÓTESIS)**.

Resolver este problema importa porque un requisito sin prueba es un requisito del que no se sabe si el sistema lo cumple, y en dispositivos con requisitos de seguridad ese hueco puede dejar una protección sin verificar **(IMPORTANCIA DE RESOLVER EL PROBLEMA)**. Si no se resuelve, la verificación seguirá siendo manual y lenta, los huecos se seguirán descubriendo tarde y los enlaces entre requisito, modelo y prueba se desactualizarán con cada cambio **(CONSECUENCIAS DE NO RESOLVER EL PROBLEMA)**. Resolverlo, en cambio, reduce el trabajo manual, da una cobertura medible por requisito, genera la trazabilidad de forma automática y produce resultados repetibles **(BENEFICIOS DE RESOLVER EL PROBLEMA)**.

No partimos de cero. La literatura reciente estudia, por un lado, la generación de modelos SysML v2 con modelos de lenguaje (SysTemp, Stein et al., SysMBench, LaVoie et al., Dehn et al.) y, por otro, la generación de casos de prueba desde requisitos (Yang et al., Bhatia et al., Karmouda et al., Korraprolu et al.); además, existen herramientas para trabajar con SysML v2, como sysmlpy y la implementación piloto. LaVoie et al. muestran incluso que un bucle de corrección guiado por un verificador eleva mucho la validez de los modelos frente a una sola generación, aunque sin generar pruebas. Sin embargo, en los trabajos que hemos leído estas dos líneas aparecen separadas: unos generan el modelo y otros las pruebas, y no hemos encontrado ninguno que los una con ejecución y trazabilidad **(TRABAJOS EXISTENTES)**.

Por eso proponemos req2model-test, una herramienta web en la que se suben los requisitos de un dispositivo. Un modelo de lenguaje genera con ellos una descripción estructurada del sistema; una validación determinista la comprueba y le devuelve los errores a la IA para que corrija; un paso sin IA deriva de ella el modelo SysML v2 y las pruebas; y pytest ejecuta las pruebas contra dispositivos simulados para producir un informe con trazabilidad **(SOLUCIÓN PROPUESTA)**. Para comprobar la hipótesis mediremos, en la herramienta y en la IA directa, el porcentaje de requisitos verificados por una prueba correcta, según la revisión independiente de dos personas, y el porcentaje de errores inyectados que detectan las pruebas, repitiendo cada generación varias veces sobre el enchufe inteligente. La cerradura, que no se usará durante el desarrollo, servirá para analizar si los resultados se mantienen con requisitos no vistos **(PARÁMETROS PARA CORROBORAR LA HIPÓTESIS)**.

## Objetivos

### Objetivo general

> Desarrollar una herramienta web que, a partir de requisitos de dispositivos IoT sobre MQTT, genere con IA una descripción estructurada validada sin IA y derive de ella un modelo SysML v2 y pruebas ejecutables trazadas, para garantizar el enlace formal entre requisito, modelo y prueba que hoy se pierde al hacerlo a mano o con IA directa.

### Objetivos específicos

| ID | Objetivo específico | Resultado en el repositorio | Criterio de aceptación | Traza a |
|---|---|---|---|---|
| **OE1** | Analizar el estado del arte sobre generación de modelos SysML v2 y de pruebas desde requisitos con IA. | Sección "Estado del arte" y tabla comparativa en `docs/`. | Al menos 6 trabajos con referencia verificada (3 o más artículos científicos y 1 o más herramientas), consultados en al menos 2 bases bibliográficas, y una conclusión sobre qué hueco cubre el proyecto. | Causa; Trabajos existentes |
| **OE2** | Diseñar la arquitectura del sistema: esquema de la descripción estructurada, vocabulario de pasos de prueba, plantillas de transformación y separación entre generación, validación y ejecución. | ADRs y especificaciones OpenSpec en el repositorio. | Cada decisión de arquitectura clave tiene un ADR, cada componente una especificación, y el esquema valida los requisitos del enchufe. | Causa; Propuesta; Estándares |
| **OE3** | Implementar el flujo completo: generación, validación, transformación, ejecución e informe, con web, backend y dispositivos simulados. | Código, Docker Compose y pipeline de CI. | Un solo comando levanta el sistema y ejecuta el flujo sin credenciales, y el CI pasa. | Solución propuesta |
| **OE4** | Evaluar la hipótesis comparando la herramienta con la misma IA usada directamente, con errores inyectados y con requisitos no usados en el desarrollo. | Informe de resultados con las métricas, el procedimiento y las salidas de la IA guardadas. | Las métricas principales están medidas en ambas ramas con varias ejecuciones, con media y variación, y el informe acepta o rechaza la hipótesis sea cual sea el resultado. | Hipótesis; Validación de la propuesta |

## Estado del arte preliminar

### Búsqueda

**Fecha de consulta:** 2026-12-04.

**Bases y cadenas.** Se buscó con tres cadenas booleanas en IEEE Xplore y ACM Digital Library (Full-Text Collection, búsqueda en todo el texto), desde la red de la universidad:

| Cadena | IEEE Xplore | ACM DL |
|---|---|---|
| 1. `("large language model*" OR LLM OR "generative AI") AND (SysML OR "system model*" OR MBSE) AND requirement*` | 151 | 1.037 |
| 2. `("large language model*" OR LLM) AND ("test case generation" OR "test generation") AND requirement*` | 101 | 1.196 |
| 3. `("model-based testing") AND (MQTT OR "Internet of Things")` | 37 | 121 |

Los trabajos de la tabla comparativa se seleccionaron por su cercanía al problema: generación de modelos SysML v2 o de pruebas a partir de requisitos con LLM, y pruebas de comunicación MQTT. Además de IEEE Xplore y ACM DL, algunos trabajos proceden de SpringerLink, MDPI y arXiv.

### Verificación de las referencias

Todas las referencias se comprobaron abriendo su DOI o URL, y las cifras citadas en la tabla se contrastaron con el texto completo de cada artículo. Los tres trabajos más cercanos a nuestro problema (LaVoie et al., Dehn et al. y Korraprolu et al.) se leyeron completos.

De los 13 artículos, nueve tienen revisión por pares: cuatro en revista (Stein et al., Cámara et al., Yang et al. y Schäfer et al.) y cinco en congreso (Dehn et al., Karmouda et al., Wynn-Williams et al., Korraprolu et al. y Tappler et al.). Los otros cuatro (SysTemp, SysMBench, LaVoie et al. y Bhatia et al.) son preprints de arXiv.

### Tabla comparativa

**Generación de modelos SysML v2 con LLM**

| Trabajo | Enfoque | Estándares | Limitación respecto a nuestro problema | Ref. |
|---|---|---|---|---|
| **SysTemp** — Bouamra, Yun, Poisson, Armetta (2025, preprint) | Sistema multiagente que genera modelos SysML v2 desde especificaciones en lenguaje natural. La IA extrae los requisitos a un diccionario estructurado; con él, plantillas sin IA generan un esqueleto SysML v2 que la IA completa, y un analizador señala los errores de sintaxis para que la IA los corrija. Con cinco casos de bicicletas, GPT-4 Turbo y Claude 3.5 Sonnet, la sintaxis convergió en 4 de 5 casos con plantilla y en 1 de 5 sin ella. | SysML v2 | La IA escribe el modelo final, que solo se valida en sintaxis; la semántica queda como trabajo futuro. No genera pruebas ni trazabilidad. | [1] |
| **Stein et al.** (2026, revista *AI*, MDPI) | Flujo de cinco fases con una persona en el bucle; cuatro LLM y cinco estrategias de prompt generan requisitos, bloques y máquinas de estado SysML v2 en un caso de batería de tracción. La sintaxis se comprueba importando el código en Cameo. | SysML v2 (textual) | Un solo caso, una generación por configuración y sin pruebas estadísticas. No genera pruebas ejecutables. | [2] |
| **SysMBench** — Jin et al. (2025, preprint) | Benchmark de 151 escenarios y métrica SysMEval; evalúa 17 LLM. El mejor SysMEval-F1 fue 62 %, logrado por un modelo abierto (Qwen3-32B). | SysML v2 (textual) | Evalúa modelos, no pruebas; los modelos generados se evalúan por similitud con una referencia, no compilándolos ni ejecutándolos. Útil como referencia de la dificultad de la tarea. | [3] |
| **LaVoie et al.** (2026, preprint) | Un LLM genera un modelo SysML v2 y un verificador de producción (SysIDE) le devuelve los errores para que corrija, hasta que no queda ninguno. Sobre SysMBench y cuatro LLM, la validez pasa del 51,16 % a la primera al 100 % con el bucle, en 604 casos. | SysML v2 | Solo valida la conformidad; los autores no evalúan la corrección semántica ni la trazabilidad. No genera pruebas. Respalda nuestro bucle de validación y la comparación con la IA directa. | [4] |
| **Cámara et al.** (2023, revista *Software and Systems Modeling*) | Informe de experiencia sobre la capacidad de ChatGPT para crear modelos UML. | UML, OCL | Modelos sintácticamente correctos pero con errores semánticos, y muy variables entre sesiones con el mismo prompt. No aborda pruebas. Justifica repetir cada generación. | [5] |
| **Dehn et al.** (2025, congreso IEEE ISSE) | Genera modelos SysML v2 desde los requisitos de un elevalunas eléctrico con GPT-5. Compara cuatro configuraciones de prompt con tres ejecuciones cada una y comprueba la sintaxis con un analizador; solo las configuraciones con ejemplos (few-shot) pasan el analizador, y el F1 de extracción sube del 86 % al 98 %. Mide la trazabilidad entre requisitos, funciones, elementos lógicos y físicos. | SysML v2 | Un solo caso. La trazabilidad se queda dentro del modelo: no genera pruebas ni las ejecuta. | [6] |

**Generación de pruebas con LLM**

| Trabajo | Enfoque | Estándares | Limitación respecto a nuestro problema | Ref. |
|---|---|---|---|---|
| **Yang et al.** (2026, revista *ACM TOSEM*) | Revisión de la generación de pruebas desde requisitos: tipos de requisitos, enfoques, herramientas y evaluaciones. | Ninguno específico | Es una revisión: no propone una herramienta ni trata la trazabilidad con un modelo SysML. | [7] |
| **Bhatia et al.** (2024, preprint) | Cadena de prompts a ChatGPT (el artículo cita GPT-4o Turbo y GPT-4 Turbo) para diseñar casos de prueba por caso de uso en cinco documentos de requisitos. El 87,7 % de los casos fueron válidos (72,5 % ya implementados y 15,2 % válidos pero no considerados antes). | Ninguno | Cinco proyectos; la calidad la juzgan los propios desarrolladores, sin acuerdo entre revisores; el 30 % de las redundancias marcadas eran falsos positivos. Sin modelo, ejecución ni trazabilidad. | [8] |
| **Karmouda et al.** (2026, Springer, LNNS vol. 1677) | Claude 3.5 Sonnet extrae antecedentes y consecuentes de requisitos funcionales (dataset PURE); few-shot obtuvo el mejor F1. | Ninguno | Solo extrae condiciones, no genera pruebas ni modelo; tiene dificultades con condicionales sin marcar. | [9] |
| **TestPilot** — Schäfer et al. (2024, revista *IEEE TSE*) | Genera pruebas unitarias de JavaScript con un LLM y reintenta las que fallan con el mensaje de error. Mediana de cobertura de sentencias del 70,2 % en 25 paquetes npm. | Ninguno | Genera pruebas desde el código, no desde requisitos, y sin modelo del sistema. Muestra el valor de realimentar los errores al LLM. | [10] |
| **Wynn-Williams et al.** (2025, congreso FSE Companion) | Con un fabricante de automoción, genera scripts de prueba ejecutables (ecu.test) a partir de especificaciones informales de casos de prueba (IBM Rational Quality Manager), con varios LLM abiertos. La coincidencia exacta con los scripts de los ingenieros va del 49,5 % al 64,5 % de los casos. | Ninguno | Parte de especificaciones de prueba ya escritas, no de requisitos; sin modelo del sistema ni trazabilidad. | [11] |
| **Korraprolu et al.** (2025, congreso ISEC) | Compara seis LLM generando casos de prueba para 25 requisitos en lenguaje natural y los ejecuta contra modelos Simulink, midiendo la cobertura (decisión, condición, MC/DC). | Ninguno | Los modelos Simulink los hacen los autores a mano y las pruebas salen en tablas, sin trazabilidad explícita; los LLM tienen dificultades con requisitos complejos. | [12] |

**Pruebas de dispositivos MQTT**

| Trabajo | Enfoque | Estándares | Limitación respecto a nuestro problema | Ref. |
|---|---|---|---|---|
| **Tappler et al.** (2017, congreso ICST) | Aprende autómatas de cinco implementaciones de brókeres MQTT y compara los modelos para encontrar diferencias; detectó violaciones de la especificación en casi todas. | MQTT | Parte de implementaciones existentes, no de requisitos, y el análisis de las diferencias es manual. | [13] |

**Herramientas**

| Herramienta | Qué hace | Estándares | Limitación respecto a nuestro problema | Ref. |
|---|---|---|---|---|
| **sysmlpy** (v0.106.1, 2026-11-15, licencia MIT) | Biblioteca Python que interpreta la notación textual de SysML v2 y la genera de nuevo; incluye un analizador semántico. | SysML v2 y KerML (v2.1 Beta 2) | Declara que no afirma conformidad con la especificación; un análisis sintáctico correcto no garantiza un modelo correcto. | [14] |
| **SysML v2 Pilot Implementation** (Systems-Modeling, licencia EPL-2.0) | Implementación piloto de la notación textual y su visualización sobre Eclipse y Xtext, con núcleo Jupyter. | SysML v2, KerML | Orientada a Eclipse y Jupyter con Java 21; no automatiza la generación de pruebas. | [15] |

### Hueco que cubre nuestra propuesta

En los trabajos que hemos leído, la generación de modelos SysML v2 con LLM y la generación de pruebas desde requisitos aparecen en trabajos distintos:

- Los que **generan modelos** se detienen en la validez sintáctica.
- Los que **generan pruebas desde requisitos** producen descripciones que no se ejecutan o, cuando se ejecutan (Korraprolu et al.), lo hacen contra un modelo construido a mano y sin trazabilidad.
- Dehn et al. mantienen la trazabilidad dentro del modelo, pero no generan pruebas.
- SysTemp usa plantillas para el esqueleto del modelo, pero la IA escribe el modelo final. En nuestra propuesta la IA solo produce la descripción estructurada, y tanto el modelo como las pruebas se generan enteramente sin IA.

No hemos encontrado uno que genere modelo y pruebas a la vez, los valide de forma determinista, ejecute las pruebas y mantenga la trazabilidad requisito-modelo-prueba. Es una conclusión limitada a los trabajos revisados, no a una revisión sistemática.

## Propuesta

### Flujo

La herramienta funciona en cuatro etapas. Solo la primera usa IA; las otras tres son programas deterministas, que con la misma entrada dan siempre el mismo resultado.

```mermaid
flowchart TD
    A["Requisitos del dispositivo<br/>+ contexto MQTT"] --> B["1. Generación (IA)<br/>La IA describe el sistema en JSON"]
    B --> C{"2. Validación (sin IA)<br/>¿El JSON es correcto y completo?"}
    C -- "No: se le devuelven los errores" --> B
    C -- "Sí" --> D["3. Transformación (sin IA)<br/>Plantillas fijas"]
    D --> E["Modelo SysML v2"]
    D --> F["Pruebas pytest"]
    F --> G["4. Ejecución (sin IA)<br/>Pruebas contra el dispositivo simulado"]
    E --> H["Informe web<br/>cumple / falla / sin prueba + trazabilidad"]
    G --> H
```

| Etapa | Usa IA | Entra | Sale |
|---|---|---|---|
| **1. Generación** | Sí | Los requisitos (texto con identificadores) y el contexto del dispositivo (sus temas, mensajes y vocabulario MQTT). | Una descripción estructurada en JSON: partes, temas, mensajes, estados y, para cada requisito, cómo se verifica, como una secuencia de pasos. La IA no escribe SysML ni código. |
| **2. Validación** | No | La descripción en JSON. | "Correcta" o una lista de errores. JSON Schema y reglas comprueban el formato, que las referencias sean coherentes y que cada requisito tenga al menos una verificación. Si hay errores, vuelven a la IA para que corrija, con un número máximo de intentos. |
| **3. Transformación** | No | La descripción validada. | El modelo SysML v2, con cada requisito enlazado a su verificación (`verification def` y `verify`), y las pruebas pytest. Los dos salen de la misma descripción, por eso la trazabilidad es real. sysmlpy comprueba además el modelo, como control secundario. |
| **4. Ejecución e informe** | No | Las pruebas y el dispositivo simulado. | El resultado de cada prueba, que decide si el requisito se cumple. La web muestra qué requisitos se cumplen, fallan o no tienen prueba, con sus enlaces al modelo y a la prueba. |

### Ejemplo con un requisito

**Requisito de entrada.**
> REQ-003: El enchufe debe encenderse al recibir la orden ON y confirmar su estado en menos de 1 segundo.

**1. Generación.** La IA no escribe la prueba: la describe con pasos del vocabulario cerrado.

```json
{
  "id": "VER-003",
  "verifica": "REQ-003",
  "pasos": [
    {"tipo": "publicar", "tema": "cmnd/enchufe/POWER", "mensaje": "ON"},
    {"tipo": "esperar_mensaje", "tema": "stat/enchufe/POWER", "mensaje": "ON", "plazo_ms": 1000}
  ]
}
```

**2. Validación.** Se comprueba que `REQ-003` existe, que los dos temas están en el contexto del dispositivo, que los tipos de paso son conocidos y que el plazo es un número.

**3. Transformación.** Cada tipo de paso tiene una plantilla fija. Con ellas se genera la prueba:

```python
def test_VER_003():
    """Verifica REQ-003."""
    mqtt.publish("cmnd/enchufe/POWER", "ON")
    assert mqtt.wait_for("stat/enchufe/POWER", "ON", timeout_ms=1000)
```

Y, con otra plantilla, su parte del modelo SysML v2:

```
verification def VER_003 {
    subject enchufe : Enchufe;
    objective { verify requirement REQ_003; }
}
```

**4. Ejecución e informe.** La prueba se ejecuta contra el enchufe simulado. Si llega `ON` antes de 1 segundo, el informe marca REQ-003 como *cumple*, enlazado a `VER_003` en el modelo y a `test_VER_003` en las pruebas. Si no llega a tiempo, lo marca como *falla*.

### Vocabulario de pasos de prueba

La IA describe cada verificación con estos pasos. Hablan de MQTT, no de un dispositivo concreto:

- Publicar un mensaje en un tema.
- Esperar un mensaje en un tema dentro de un plazo.
- Comprobar que no llega ningún mensaje.
- Comparar el contenido de un mensaje: campos de un JSON, rangos numéricos y formatos.
- Comprobar que un tema se publica con una periodicidad dada.
- Comprobar el mensaje de última voluntad (last will).
- Fijar un estado previo antes de la prueba.
- Conectar sin credenciales o publicar en un tema no permitido.

Un requisito que no se puede expresar con ellos se marca como "sin prueba", en lugar de inventar una.

### Decisiones técnicas

- **IA restringida:** las herramientas de serie del agente se desactivan (no edita archivos ni ejecuta comandos). La IA entrega su resultado mediante una herramienta propia que lo valida.
- **LLM:** Copilot SDK con suscripción a GitHub Copilot. El modelo concreto se elegirá antes de la evaluación y será el mismo para la herramienta y para la referencia.
- **Ejecución intercambiable:** la capa de ejecución es un adaptador; solo se implementa MQTT.
- **Salidas guardadas:** la descripción estructurada, el modelo, las pruebas, los prompts, el modelo y la versión del LLM y la fecha se guardan en el repositorio, para que el pipeline funcione con un solo comando y sin credenciales. La generación nueva es un paso opcional.
- **Despliegue:** Docker Compose con web, backend, bróker Mosquitto (con usuario, contraseña y ACL, sin TLS) y dispositivos simulados.
- **Interfaz:** backend en Python (FastAPI) y web en React con tres pantallas: subir requisitos, ver el resultado (modelo, pruebas y validación) y ver el informe. Se construye después de que el flujo funcione por línea de comandos.

### Alcance y limitaciones

- **Para qué está pensada:** dispositivos IoT sobre MQTT cuyos requisitos se pueden comprobar observando sus mensajes. Lo específico de cada dispositivo entra como dato en el contexto, no en el código.
- **Qué afirmamos:** que funciona con los dos dispositivos con los que se comprueba. No afirmamos que funcione con cualquiera.
- **Qué queda fuera:** requisitos no observables por mensajes (consumo, temperatura física), rendimiento con muchos dispositivos y seguridad avanzada (TLS, gestión completa de permisos). Otras tecnologías requerirían un adaptador de ejecución nuevo.
- Los dispositivos son simulados en Python y sirven de banco de pruebas; no son el producto.

### Casos de estudio

| Caso | Fuente | Requisitos | Uso |
|---|---|---|---|
| **Enchufe/relé inteligente** tipo Tasmota | Documentación MQTT de Tasmota [17] y ETSI EN 303 645 [16] | Unos 20, funcionales y de seguridad | Desarrollo y evaluación de la hipótesis |
| **Cerradura inteligente** | Contrato MQTT de Home Assistant [18] | Unos 10 | Solo evaluación (requisitos no vistos durante el desarrollo) |

- Los requisitos de seguridad se limitan a lo comprobable sin infraestructura pesada: rechazar conexiones sin credenciales y mensajes en temas no permitidos.
- Los requisitos derivados de documentación son interpretaciones del grupo; cada uno cita la sección de la que procede.

### Si da tiempo

- **Normalización de requisitos escritos de forma libre:** el LLM los ordena en una plantilla y una persona los revisa en la web. Si falta un dato, se marca y no se inventa.
- **Nodo sensor** según la convención Homie, como segundo dispositivo de evaluación.

## Validación de la propuesta

### Referencia de comparación

La misma IA, con el mismo modelo, por el mismo Copilot SDK, con los mismos requisitos, contexto y un ejemplo del formato de prueba, pero **sin** descripción estructurada, **sin** validación, **sin** bucle de corrección y **sin** herramientas. Es lo que haría cualquiera hoy sin nuestra herramienta, así que mide lo que aporta nuestro enfoque y no solo lo que aporta la IA.

### Métricas principales (deciden la hipótesis)

| Métrica | Definición | Umbral |
|---|---|---|
| **Requisitos verificados por una prueba correcta** | % de requisitos con al menos una prueba que dos revisores consideran correcta, por separado, con una lista de comprobación: ¿prueba la condición del requisito?, ¿comprueba el resultado esperado?, ¿respeta el plazo o el umbral? | Herramienta ≥ referencia + 15 puntos porcentuales |
| **Detección de errores inyectados** | % de los errores introducidos a propósito en el simulador (entre 5 y 10) que hacen fallar al menos una prueba. | Herramienta ≥ referencia + 15 puntos porcentuales |

### Métricas de control (no deciden la hipótesis)

| Métrica | Definición |
|---|---|
| **Cobertura estructural** | % de requisitos con al menos una prueba trazada. Con la herramienta debería ser cercana al 100 % por construcción, porque la validación lo exige. |
| **Validez de la generación** | % de generaciones que pasan la validación a la primera y tras las correcciones. |
| **Validez del modelo** | % de modelos SysML v2 que sysmlpy acepta, en la herramienta y en la referencia. |
| **Expresabilidad** | % de requisitos de cada dispositivo que se pueden expresar con el vocabulario de pasos. Mide hasta dónde llega la herramienta. |

### Datos

- **Enchufe:** para aceptar o rechazar la hipótesis.
- **Cerradura:** para el análisis de generalización.

### Procedimiento

1. Fijar los requisitos y el contexto de ambos dispositivos a partir de las fuentes públicas.
2. Implementar los simuladores e inyectar los errores en versiones alternativas de cada uno.
3. Ejecutar la herramienta y la referencia varias veces por dispositivo y guardar todas las salidas, porque el LLM varía entre ejecuciones.
4. Ejecutar todas las pruebas generadas contra el simulador correcto y contra cada versión con errores.
5. Dos revisores evalúan por separado las pruebas de una corrida por rama; se informa su grado de acuerdo.
6. Calcular las métricas con media y variación, y aceptar o rechazar la hipótesis con los datos del enchufe. Los resultados de la cerradura se informan como análisis de generalización; si bajan, se informa como hallazgo.

### Validador del modelo

sysmlpy (Python), como control secundario. Si no resultara adecuado con los modelos generados o en CI, el sistema funcionaría sin él y se documentaría.

## Estándares implicados

| Estándar | Para qué se usa |
|---|---|
| **SysML v2** | Modelo lógico generado, con requisitos (`requirement def`) y verificaciones (`verification def`, `verify`). |
| **MQTT (OASIS)** [19] | Protocolo de comunicación entre las pruebas y los dispositivos simulados. |
| **JSON Schema** | Formato y validación de la descripción estructurada que genera el LLM. |
| **OpenAPI** | Documentación automática de la API del backend. |
| **ETSI EN 303 645** (v2.1.1, 2020-06) [16] | Fuente de requisitos de seguridad IoT. |
| **Documentación MQTT de Tasmota y de Home Assistant** [17], [18], [21] | Fuente de requisitos del enchufe y de la cerradura (documentación de producto, no estándares). |
| **Convención Homie v5.0.0** [20] | Fuente de requisitos del nodo sensor, solo si da tiempo (convención de comunidad, no estándar formal). |

## Declaración de uso de IA

| Dónde | Herramienta | Uso |
|---|---|---|
| **Planteamiento** | Claude (Anthropic) | El grupo redactó el borrador de este documento, incluida la búsqueda y la lectura de sus referencias. Claude se usó para revisarlo críticamente, buscar trabajos adicionales (LaVoie et al., Cámara et al., Schäfer et al. y Tappler et al.) y redactar los cambios que acordó el grupo en la hipótesis, los objetivos, la propuesta y la validación. La hipótesis y los objetivos son decisión del grupo, que puede defenderlos. |
| **Sistema** | Copilot SDK | Forma parte de la herramienta: genera la descripción estructurada a partir de los requisitos, y también se usa para la referencia de comparación. |
| **Desarrollo** | OpenSpec | Guía el desarrollo a partir de especificaciones versionadas en el repositorio. |

## Referencias

### Estado del arte

1. Bouamra, Y., Yun, B., Poisson, A., Armetta, F. *SysTemp: A Multi-Agent System for Template-Based Generation of SysML v2.* arXiv:2506.21608, 2025. https://arxiv.org/abs/2506.21608
2. Stein, A., Kizgin, U. V., Waldmann, N., Käberich, B., Ben Salem, S., Dlugosch, A., Thakur, A. K., Vietor, T. *Prompt-Strategy-Driven SysML-v2 Artefact Generation Using Large Language Models for Model-Based Systems Engineering.* AI (MDPI) 7(8), 274, 2026. https://doi.org/10.3390/ai7080274
3. Jin, D., Jin, Z., Li, L., Fang, Z., Li, J., Chen, X. *A System Model Generation Benchmark from Natural Language Requirements.* arXiv:2508.03215, 2025. https://arxiv.org/abs/2508.03215
4. LaVoie, C., Andujar Lugo, E., Topcu, T. G., Kara, L. B. *Natural-Language to SysMLv2 Translation via Conformance-Driven Iterative Refinement.* arXiv:2607.14162, 2026. https://arxiv.org/abs/2607.14162
5. Cámara, J., Troya, J., Burgueño, L., Vallecillo, A. *On the assessment of generative AI in modeling tasks: an experience report with ChatGPT and UML.* Software and Systems Modeling 22(3), 781–793, 2023. https://doi.org/10.1007/s10270-023-01105-5
6. Dehn, S., Schnürer, S., Jacobs, G., Höpfner, G. *Generating SysML v2 Models from Natural Language Requirements Using Large Language Models.* IEEE International Symposium on Systems Engineering (ISSE), 2025. https://doi.org/10.1109/ISSE65546.2025.11369988
7. Yang, Z., Huang, R., Cui, C., Niu, N., Towey, D. *Requirements-Based Test Generation: A Comprehensive Survey.* ACM Transactions on Software Engineering and Methodology 35(10), 2026. https://doi.org/10.1145/3771727
8. Bhatia, S., Gandhi, T., Kumar, D., Jalote, P. *System Test Case Design from Requirements Specifications: Insights and Challenges of Using ChatGPT.* arXiv:2412.03693, 2024. https://arxiv.org/abs/2412.03693
9. Karmouda, O., Ghaouat, M., Feuilloley, G. *Automated Test Case Generation from Natural Language Requirements Using Large Language Models.* Future Technologies Conference (FTC) 2025, vol. 3, Lecture Notes in Networks and Systems 1677, Springer, pp. 260–281. https://doi.org/10.1007/978-3-032-07995-4_18
10. Schäfer, M., Nadi, S., Eghbali, A., Tip, F. *An Empirical Evaluation of Using Large Language Models for Automated Unit Test Generation.* IEEE Transactions on Software Engineering 50(1), 85–105, 2024. https://doi.org/10.1109/TSE.2023.3334955
11. Wynn-Williams, S., Tyrrell, R., Pantelic, V., Lawford, M., Menghi, C., Nalla, P., Artail, H. *Can Generative AI Produce Test Cases? An Experience from the Automotive Domain.* Companion Proceedings of the 33rd ACM International Conference on the Foundations of Software Engineering (FSE Companion '25), 2025. https://doi.org/10.1145/3696630.3728568
12. Korraprolu, B. R., Pinninti, P., Reddy, Y. R. *Test Case Generation for Requirements in Natural Language - An LLM Comparison Study.* 18th Innovations in Software Engineering Conference (ISEC 2025), ACM, 2025. https://doi.org/10.1145/3717383.3717389
13. Tappler, M., Aichernig, B. K., Bloem, R. *Model-Based Testing IoT Communication via Active Automata Learning.* IEEE International Conference on Software Testing, Verification and Validation (ICST), 2017. https://doi.org/10.1109/ICST.2017.32
14. sysmlpy (herramienta). https://pypi.org/project/sysmlpy/
15. SysML v2 Pilot Implementation (herramienta). https://github.com/Systems-Modeling/SysML-v2-Pilot-Implementation

### Fuentes de los requisitos de los casos de estudio

16. ETSI EN 303 645 V2.1.1 (2020-06), *Cyber Security for Consumer Internet of Things: Baseline Requirements.* https://www.etsi.org/deliver/etsi_en/303600_303699/303645/02.01.01_60/en_303645v020101p.pdf
17. Tasmota, documentación *MQTT.* https://tasmota.github.io/docs/MQTT/
18. Home Assistant, *MQTT Lock.* https://www.home-assistant.io/integrations/lock.mqtt/
19. OASIS, *MQTT Version 5.0* (OASIS Standard, 2019-03-07). https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html
20. The Homie convention v5.0.0 (2025-05-11). https://homieiot.github.io/specification/
21. Home Assistant, *MQTT Sensor.* https://www.home-assistant.io/integrations/sensor.mqtt/
