# Tareas

## 1. Validación

- [x] 1.1 Añadir `jsonschema`, `jinja2`, `paho-mqtt` y `sysmlpy` con versión exacta a las dependencias principales de `backend/pyproject.toml` y regenerar `requirements.lock`; verificar con `pip install` en un venv limpio.
- [x] 1.2 Implementar la validación con el schema y la conversión de errores al formato del contrato; verificar con pytest usando como **doble** de la descripción `ejemplos/enchufe.descripcion.json` y copias mutadas (sin plazo, paso inventado, propiedad desconocida).
- [x] 1.3 Implementar las reglas de coherencia (ids únicos, referencias, temas declarados, `estado_previo` primero, `comparar_contenido` con espera previa, `sin_prueba`) con un caso de prueba por `codigo`, y la orden `python -m req2model.validacion`; verificar con `pytest` y con la orden sobre el ejemplo (imprime `[]`).

## 2. Modelo SysML v2

- [x] 2.1 Comprobar con sysmlpy la sintaxis de `requirement def`, `verification def` y `verify` sobre un modelo mínimo escrito a mano; verificar que sysmlpy lo analiza sin errores.
- [x] 2.2 Escribir la plantilla del modelo; verificar con pytest que el modelo del ejemplo contiene `REQ_001`…`REQ_004` y `VER_001`…`VER_003`, que sysmlpy lo acepta y que dos generaciones son idénticas.

## 3. Pruebas pytest

- [x] 3.1 Implementar la biblioteca de pasos y el **doble** de bróker en memoria; verificar con pytest cada paso en su caso que pasa y en el que falla (incluidos conexión anónima y publicación denegada).
- [x] 3.2 Escribir las plantillas de pruebas (una por tipo de paso) con `test_VER_NNN` y `@pytest.mark.verifica`; verificar con pytest que las pruebas generadas desde el ejemplo se recogen con `pytest --collect-only` y pasan contra un dispositivo de juguete que responde al ejemplo sobre el bróker en memoria.
- [x] 3.3 Implementar `python -m req2model.transformacion <corrida>`, que valida antes de transformar; verificar con pytest sobre una corrida temporal creada desde el ejemplo y con una descripción inválida.

## Seguimiento del flujo

- Archivar justo después de `contrato-descripcion`, con `main` actualizado.
- En el hito de integración, ejecutar las pruebas generadas del ejemplo contra el simulador real del enchufe.
