# Revisiones manuales de las pruebas

Aquí se guardan las revisiones de los dos revisores (Gustavo Lucca y Javier Lopez) para la métrica «requisitos verificados por una prueba correcta». Cada revisor trabaja por separado y no comenta sus respuestas con el otro hasta que los dos han entregado su archivo.

## Archivos

- `plantilla.csv`: la cabecera que debe tener cada revisión.
- `<corrida>.<revisor>.csv`: una revisión. Por ejemplo, `20261207-1748-enchufe-herramienta-1.javier.csv`. `<corrida>` es el nombre de la carpeta de `salidas/` y `<revisor>` es `gustavo` o `javier`.

## Formato

Es un CSV separado por comas, en UTF-8, con **una fila por requisito** de `entradas/<dispositivo>/requisitos.json`, incluidos los que no tienen prueba.

| Columna | Contenido |
|---|---|
| `requisito` | Identificador del requisito, por ejemplo `REQ-001`. |
| `pruebas` | Las pruebas de `salidas/<corrida>/pruebas/` que llevan `@pytest.mark.verifica` con ese requisito, separadas por espacios. Una prueba con dos marcadores aparece en los dos requisitos. Vacía si no hay ninguna. |
| `prueba_revisada` | La prueba que el revisor juzga. Si hay varias, la que mejor verifica el requisito. Vacía si no hay pruebas. |
| `condicion` | ¿La prueba provoca la condición del requisito? `si` o `no`. |
| `resultado` | ¿Comprueba el resultado esperado? `si` o `no`. |
| `plazo` | ¿Respeta el plazo o el umbral del requisito? `si`, `no` o `na` si el requisito no tiene plazo ni umbral. |
| `comentario` | Opcional. Breve justificación, sobre todo cuando alguna respuesta es `no`. |

Si una fila tiene `pruebas` vacía, `condicion`, `resultado` y `plazo` se dejan vacías.

## Cómo se calcula

- Una prueba es **correcta** para un revisor si `condicion` y `resultado` son `si`, y `plazo` es `si` o `na`.
- Un requisito **cuenta como verificado** si su `prueba_revisada` es correcta. Como el revisor elige la mejor de las pruebas trazadas, equivale a que al menos una prueba sea correcta.
- El valor de cada revisor en una corrida es el número de requisitos verificados entre el número total de requisitos del dispositivo, en porcentaje.
- El **acuerdo** es el porcentaje de requisitos en los que los dos revisores llegan a la misma conclusión (verificado o no verificado).
