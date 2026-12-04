# Qué vamos a hacer

Proyecto final de Digitalización de Ingeniería de Sistemas Complejos, Tema 5: generación automática de modelos y pruebas desde requisitos. Repositorio: `req2model-test`. Entrega: 10 de diciembre de 2026.

Este documento explica la idea en lenguaje sencillo. El detalle (hipótesis, objetivos, estado del arte y referencias) está en el [planteamiento del problema](00-planteamiento.md).

## El problema

Cuando un equipo recibe los requisitos de un sistema en texto, tiene que escribir a mano el modelo del sistema y las pruebas para comprobar cada requisito. Es un trabajo lento. Además, es fácil que algún requisito se quede sin prueba, o que haya pruebas de las que nadie sabe qué requisito comprueban.

La causa es que el paso de requisito a modelo y de modelo a prueba se hace a mano y sin un vínculo explícito entre los tres. Y cuando se usa IA generativa para acelerarlo, lo habitual es pedirle directamente el modelo o el código, sin una representación intermedia que se pueda validar antes de usarla.

## Qué proponemos

Una herramienta web en la que una persona sube los requisitos de un dispositivo y obtiene, de forma automática:

1. Un **modelo** del sistema en SysML v2, el lenguaje estándar de modelado de sistemas.
2. **Pruebas** que comprueban cada requisito, obtenidas a partir del modelo.
3. Un **informe** que muestra qué requisitos se cumplen, cuáles fallan y cuáles no tienen prueba, con cada requisito enlazado a su elemento del modelo y a su prueba.

La IA solo describe el sistema; el modelo y las pruebas los genera un programa a partir de esa descripción. El veredicto de si una prueba pasa o falla lo da el resultado de ejecutarla, nunca la IA.

## Cómo funciona

La herramienta funciona en cuatro etapas. Solo la primera usa IA; las otras tres son programas que, con la misma entrada, dan siempre el mismo resultado.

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

1. **Generación (IA).** La persona entrega los requisitos, cada uno con su identificador, y un contexto breve del dispositivo (los mensajes MQTT que usa y su vocabulario). La IA produce una descripción estructurada del sistema: sus partes, los mensajes que envía y recibe, sus estados y, para cada requisito, cómo se verifica. No escribe directamente SysML ni código de pruebas.
2. **Validación (sin IA).** Un programa comprueba que la descripción cumple el formato, que las referencias son coherentes y que cada requisito tiene al menos una verificación. Si algo falla, se le devuelven los errores a la IA para que corrija.
3. **Transformación (sin IA).** A partir de la descripción validada se generan con plantillas fijas el modelo SysML v2 (con cada requisito enlazado a su verificación) y las pruebas ejecutables. Como los dos salen de la misma descripción, la trazabilidad es real.
4. **Ejecución e informe (sin IA).** Las pruebas se ejecutan con pytest contra un dispositivo simulado, y el resultado de cada ejecución decide si el requisito se cumple. La web muestra el informe.

El [planteamiento](00-planteamiento.md#ejemplo-con-un-requisito) recorre estas etapas con un requisito de ejemplo.

**Vocabulario de pasos.** La IA describe cada prueba como una secuencia de pasos de tipos conocidos, y un programa los traduce a código con plantillas fijas. Los pasos hablan de MQTT, no de un dispositivo concreto:

- Publicar un mensaje en un tema.
- Esperar un mensaje en un tema dentro de un plazo.
- Comprobar que no llega ningún mensaje.
- Comparar el contenido de un mensaje: campos de un JSON, rangos numéricos y formatos.
- Comprobar que un tema se publica con una periodicidad dada.
- Comprobar el mensaje de última voluntad (last will) al desconectarse el dispositivo.
- Dejar el dispositivo en un estado previo antes de la prueba.
- Conectar sin credenciales o publicar en un tema no permitido.

Un requisito que no se puede expresar con estos pasos se marca como "sin prueba", en lugar de inventar una.

Primero construimos todo el flujo por línea de comandos. La web se añade encima cuando el flujo ya funciona.

## La web

Sencilla, con tres pantallas:

1. **Subir requisitos:** cargar el archivo de requisitos y el contexto del dispositivo, y lanzar el proceso.
2. **Resultado:** el modelo SysML v2 y las pruebas generadas, con su estado de validación.
3. **Informe:** tabla de requisitos con su veredicto (cumple, falla, sin prueba) y enlaces a su elemento del modelo y a su prueba, más las métricas de cobertura.

## Dónde lo aplicamos

La herramienta está pensada para dispositivos IoT que se comunican por MQTT (un protocolo de mensajes muy usado en IoT) y cuyos requisitos se pueden comprobar observando sus mensajes. Lo específico de cada dispositivo (sus temas, mensajes y vocabulario) entra como dato en el contexto, no en el código, así que cambiar de dispositivo no exige cambiar la herramienta. La comprobamos con dos dispositivos; no afirmamos que funcione con cualquiera.

Los dispositivos son simulados y sus requisitos salen de documentación pública, no los inventamos. Incluyen requisitos funcionales y de seguridad básica.

- **Caso principal: un enchufe inteligente** basado en la documentación MQTT de Tasmota, con unos 20 requisitos. El simulador reproduce ese comportamiento documentado, así que no está hecho a la medida de las pruebas.
- **Caso de evaluación: una cerradura inteligente** basada en el contrato MQTT de Home Assistant, con unos 10 requisitos. No la usamos durante el desarrollo: sirve para comprobar si la herramienta funciona con requisitos que no ha visto.
- **Seguridad básica:** requisitos tomados de la norma ETSI EN 303 645, limitados a lo que se puede comprobar sin infraestructura pesada, como rechazar conexiones sin credenciales o mensajes en temas no permitidos.

## Cómo sabremos si funciona

**Hipótesis:** si el modelo y las pruebas se generan con la herramienta (descripción estructurada, validación y generación automática), entonces el porcentaje de requisitos verificados por una prueba correcta y el porcentaje de errores inyectados que se detectan son al menos 15 puntos porcentuales mayores, respecto a usar la misma IA directamente con un prompt simple.

Puntos porcentuales significa la diferencia directa entre los dos porcentajes. Por ejemplo, si la IA directa genera pruebas correctas para el 55 % de los requisitos y la herramienta para el 70 %, la mejora es de 15 puntos (70 − 55). No es lo mismo que "un 15 % más", que partiendo de 55 % sería solo un 63 %.

**Referencia de comparación.** La misma IA, con el mismo modelo y por el mismo Copilot SDK, con los mismos requisitos y contexto, a la que se le pide directamente el modelo SysML v2 y las pruebas, sin descripción estructurada, sin validación y sin bucle de corrección. Es lo que haría cualquiera hoy sin nuestra herramienta. Así medimos lo que aporta nuestro enfoque y no solo lo que aporta la IA.

**Métricas principales (las que deciden la hipótesis):**

- **Requisitos verificados por una prueba correcta.** Dos miembros del equipo revisan por separado cada prueba contra su requisito con una lista de comprobación corta: ¿prueba la condición del requisito?, ¿comprueba el resultado esperado?, ¿respeta el plazo o el umbral? Se informa también en cuántos casos coinciden los dos revisores.
- **Errores detectados.** Porcentaje de errores introducidos a propósito en el simulador (entre 5 y 10) que detectan las pruebas.

**Métricas de control:**

- Cobertura estructural: requisitos con al menos una prueba trazada. Con nuestra herramienta debería ser cercana al 100 % por construcción, porque la validación lo exige.
- Porcentaje de generaciones que pasan la validación a la primera y tras las correcciones.
- Porcentaje de modelos SysML v2 que acepta el analizador sysmlpy, en la herramienta y en la referencia.
- **Expresabilidad:** porcentaje de requisitos de cada dispositivo que se pueden expresar con el vocabulario de pasos. Es la medida directa de hasta dónde llega la herramienta.

Como la IA no responde siempre igual, tanto la herramienta como la referencia se ejecutan varias veces y se informa la media y la variación.

**Análisis complementarios (fuera de la hipótesis):**

- **Requisitos no vistos:** las mismas métricas con la cerradura, para ver si los resultados se mantienen. Si bajan, se informa como hallazgo.

## Estándares

- **SysML v2:** modelo del sistema, requisitos y verificaciones.
- **MQTT:** comunicación con el dispositivo simulado.
- **ETSI EN 303 645:** fuente de los requisitos de seguridad.
- **JSON Schema:** formato de la descripción estructurada que genera la IA.
- **OpenAPI:** la API del backend, documentada de forma automática.

## Qué nos diferencia de lo que ya existe

Los trabajos que hemos revisado generan con IA el modelo SysML v2 o las pruebas, pero no las dos cosas a la vez con trazabilidad y ejecución. En casi todos, la IA escribe directamente el modelo o el código; el más cercano (SysTemp) usa plantillas solo para el esqueleto del modelo y la IA lo completa. En nuestra propuesta la IA solo produce la descripción estructurada, y tanto el modelo como las pruebas se generan sin IA. La comparación completa está en el [estado del arte](00-planteamiento.md#estado-del-arte-preliminar).

## Herramientas

- **Copilot SDK** (con suscripción a GitHub Copilot): la IA dentro de la herramienta. La IA no puede editar archivos ni ejecutar comandos; solo entrega su resultado a través de una herramienta propia que lo valida.
- **OpenSpec:** para guiar el desarrollo a partir de especificaciones versionadas en el repositorio.
- **Python con FastAPI** para el backend, **React** para la web, **pytest** para ejecutar las pruebas y **sysmlpy** como comprobación secundaria del modelo SysML v2.
- **Docker Compose** (web, backend, bróker Mosquitto con usuario, contraseña y ACL, y dispositivo simulado) y **GitHub Actions** para CI/CD y la documentación en GitHub Pages.

## Qué entregaremos

Un repositorio público que el profesor pueda ejecutar con un solo comando para construir, probar, generar la documentación, desplegar y ejecutar la herramienta. Las salidas de la IA quedan guardadas en el repositorio, junto con el modelo de IA usado y la fecha, de modo que el comando funciona aunque quien lo ejecute no tenga cuenta de Copilot. Con cuenta, se pueden regenerar.

## Qué no vamos a hacer

- No es una herramienta para cualquier tipo de sistema: se limita a dispositivos IoT por MQTT.
- No cubre requisitos que no se ven en los mensajes (consumo eléctrico, temperatura física) ni de rendimiento con muchos dispositivos a la vez.
- Los dispositivos simulados son un banco de pruebas, no el producto. No usamos hardware real.
- No hacemos seguridad avanzada (cifrado TLS, gestión completa de permisos).
- No importamos requisitos en formato ReqIF: la entrada son requisitos en texto con identificador.
- No incluimos el caso del sensor.

## Si da tiempo

- Aceptar requisitos escritos de forma libre: la IA los ordenaría en una plantilla y una persona los revisaría en la web antes de continuar.
- El caso del sensor (convención Homie) como segundo caso de evaluación, con un simulador pequeño de unos 10 requisitos. Los pasos de comparación de contenido y periodicidad lo hacen viable.

## Trabajo futuro

Fuera de esta entrega, pero es el camino para que la herramienta sea más general:

- **Importar el contexto del dispositivo desde una convención existente,** como Home Assistant MQTT Discovery o Homie, que ya describen muchos dispositivos de forma estándar. Añadir un dispositivo nuevo sería casi automático.
- **Ejecutar las pruebas contra dispositivos reales o firmware de terceros,** a través de la capa de ejecución intercambiable, para no depender de nuestros simuladores.
- **Ampliar el vocabulario de pasos** según los requisitos que hoy queden como "sin prueba".
