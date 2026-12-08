# transformacion-modelo-pruebas Specification

## Purpose

Genera, sin IA y con plantillas fijas, el modelo SysML v2 y las pruebas pytest a partir de una descripción validada, con nombres trazables entre requisito, elemento del modelo y prueba.

## Requirements

### Requirement: Solo descripciones válidas
La transformación DEBE (MUST) negarse a transformar una descripción que no pase la validación y terminar con un error que lo indique.

#### Scenario: Descripción inválida
- **WHEN** se transforma una corrida cuyo `descripcion.json` tiene errores
- **THEN** no se escribe `modelo.sysml` ni `pruebas/` y la orden termina con código distinto de 0

### Requirement: Modelo SysML v2
El modelo DEBE (MUST) contener un `part def` del dispositivo con sus partes, un `requirement def REQ_NNN` por requisito con su texto como `doc`, y un `verification def VER_NNN` por verificación cuyo objetivo hace `verify` de su requisito; los requisitos `sin_prueba` aparecen como `requirement def` sin verificación.

#### Scenario: Requisito verificado
- **WHEN** se transforma `ejemplos/enchufe.descripcion.json`
- **THEN** `modelo.sysml` contiene `verification def VER_001` con `verify` de `REQ_001`, y sysmlpy lo analiza sin errores

### Requirement: Pruebas pytest con plantillas por paso
Las pruebas DEBEN (MUST) generarse con una plantilla fija por tipo de paso, una función `test_VER_NNN` por verificación con `@pytest.mark.verifica("REQ-NNN")`, sin texto escrito por la IA salvo los valores de la descripción.

#### Scenario: Paso de espera
- **WHEN** una verificación contiene `{"tipo": "esperar_mensaje", "tema": "stat/enchufe/POWER", "mensaje": "ON", "plazo_ms": 1000}`
- **THEN** la prueba generada espera ese mensaje en ese tema con un plazo de 1000 ms y falla si no llega

#### Scenario: Requisito sin prueba
- **WHEN** un requisito está marcado `sin_prueba`
- **THEN** no se genera ninguna función de prueba para él

### Requirement: Semántica de los pasos
La biblioteca de pasos DEBE (MUST) implementar: `no_llega_mensaje` falla si llega cualquier mensaje en el tema durante el tiempo indicado; `periodicidad` falla si algún intervalo entre mensajes consecutivos sale de `periodo_ms ± tolerancia_ms`; `last_will` publica `desconectar` en `sim/<dispositivo>/control` y espera el mensaje indicado; `conectar_sin_credenciales` pasa solo si el bróker rechaza la conexión; y `publicar_no_permitido` pasa solo si el bróker deniega la publicación.

#### Scenario: Conexión anónima aceptada
- **WHEN** el bróker acepta una conexión sin credenciales
- **THEN** la prueba generada de `conectar_sin_credenciales` falla

### Requirement: Determinismo y legibilidad
La transformación DEBE (MUST) producir archivos idénticos byte a byte para la misma descripción, y las pruebas generadas DEBEN (MUST) poder ejecutarse con `pytest` sin modificarlas.

#### Scenario: Dos transformaciones
- **WHEN** se transforma dos veces la misma descripción
- **THEN** `modelo.sysml` y `pruebas/test_enchufe.py` son idénticos en ambas
