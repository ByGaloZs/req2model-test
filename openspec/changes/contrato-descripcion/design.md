# Diseño: contrato de la descripción estructurada

## Contexto

Ver `proposal.md`. La arquitectura de `AGENTS.md` y el ADR 0001 no cambian; este cambio solo fija los datos que se pasan las etapas. Las specs están en `specs/`.

## Decisiones

### 1. Borradores dentro del cambio

El schema y el ejemplo se revisan como archivos reales en `borradores/` de este cambio. Al aplicar, se copian a `schemas/` y `ejemplos/`. Así los cuatro revisan el contrato exacto y no una descripción en prosa.

### 2. Pasos con temas literales, no con referencias

Cada paso lleva el tema MQTT tal cual (`"tema": "cmnd/enchufe/POWER"`), no el `id` de `temas`. La plantilla de pytest lo copia directamente y la regla `tema_no_declarado` evita que la IA invente temas.

*Alternativa descartada:* referencias por `id`. Son más compactas, pero obligan a resolverlas en la transformación y hacen el JSON más difícil de revisar a mano.

### 3. `estado_previo` con pasos anidados

Un estado previo se alcanza con publicaciones y esperas MQTT normales, anidadas en el paso. No hace falta ningún canal especial hacia el simulador y sirve para cualquier dispositivo.

### 4. Tema de control solo para la última voluntad

Provocar una desconexión abrupta no se puede hacer con MQTT desde fuera del dispositivo. Por eso el banco de pruebas expone `sim/<dispositivo>/control`, que solo usa el paso `last_will`. Es parte del simulador, no del dispositivo, y lo dice la spec.

### 5. Errores con código estable

Los errores de validación llevan `codigo` además del mensaje. El generador se los pasa a la IA tal cual y la evaluación puede contar qué errores son más frecuentes.

### 6. Carpetas de datos en la raíz

`schemas/`, `ejemplos/`, `entradas/` y `salidas/` van en la raíz porque las usan varias etapas y el simulador. El ADR 0002 lo documenta. El backend las localiza con la variable `REQ2MODEL_RAIZ` (por defecto, la raíz del repositorio); en Docker se montan como volumen. Ese montaje lo hace `informe-web`, que es quien modifica `docker-compose.yml` para el flujo.

## Riesgos y compromisos

- [El vocabulario se queda corto para algún requisito] → Se marca `sin_prueba` y se mide en la expresabilidad; ampliar el vocabulario exige una versión `1.1` del schema y avisar al equipo.
- [Un cambio del contrato a mitad de semana rompe a todos] → Tras archivar este cambio, el contrato solo cambia con un cambio OpenSpec nuevo que revisan los cuatro.
- [Las órdenes y periodos reales de Tasmota difieren del simulador] → El `TelePeriod` por defecto es 10 s en lugar de 300 s para que las pruebas sean rápidas; se documenta en `contexto.md`.
