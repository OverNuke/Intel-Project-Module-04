# Ariadna · paquete de datos semilla y nodo de escalamiento (SRS v0.7)

Todo es ficticio y sintético (empresas ALFA y BETA, dominios `.example`). Cada valor es una propuesta
del anexo H del SRS y se cambia editando filas, no nodos.

## Qué trae

- `datos/*.csv`: una Data table por archivo, todas con `empresa_id`. Impórtalas en n8n con
  *Data tables → Import CSV*. Los archivos `tickets_remedy`, `registro_solicitudes`, `folios` y `errores`
  solo traen encabezados.
- `datos/politica_autonomia_v1.csv` y `_v2.csv`: V1 → V2 es cargar el otro archivo en `politica_autonomia`
  (cambia solo "Impresión y periféricos" y "Software estándar").
- `codigo/evaluar_escalamiento.js`: nodo determinista de FR-47. Copia las funciones a un Code node y pasa
  como `criterios` las filas de `politica_escalamiento` de la empresa. Recibe el texto ya enmascarado.
- `codigo/pruebas_escalamiento.js` y `politica_escalamiento_alfa.json`: pruebas que se ejecutan con
  `node pruebas_escalamiento.js` desde la carpeta `codigo/`.

## Qué cubren las pruebas y qué no

Cubren los casos T-09, T-23 a T-25, T-28 a T-37 y varios extra, y la regla de evidencia literal del Enrutador.
Las escribí yo junto con los patrones, así que pasar no demuestra que las listas cubran el lenguaje real:
faltan sinónimos, jerga y faltas de ortografía (R-31). Revisa las listas con RH y jurídico y agrega casos.

## Notas de implementación

- Los patrones son expresiones regulares sobre texto normalizado (minúsculas y sin acentos), compatibles con JavaScript.
- ESC-P4 no es solo un patrón: el código extrae montos (con "$", moneda o "mil/millón") y los compara con
  `umbral_mxn`; el patrón son las palabras de pérdida que deben ir en la misma oración.
- Las exclusiones (hipotético, ya resuelto) suprimen solo las coincidencias de las listas, no la señal válida del Enrutador.
