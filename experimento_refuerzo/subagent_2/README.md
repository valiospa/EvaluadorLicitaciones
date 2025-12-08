# Subagent 2: Investigación y Uso de Pandoc

## Objetivo

Evaluar si pandoc es una mejor herramienta que MCP Word Server para el rellenado de formularios.

## Hipótesis

Pandoc puede ser más preciso para preservar estructura de documentos Word si:
1. Convertimos Word → Markdown
2. Modificamos el Markdown con precisión
3. Convertimos Markdown → Word con template de referencia

## Estrategia

### Fase 1: Investigación
1. Convertir ANEXOS_ECO.docx a Markdown
2. Analizar si la estructura de tablas se preserva
3. Determinar si es viable modificar el Markdown

### Fase 2: Implementación (si Fase 1 es exitosa)
1. Crear herramienta para modificar Markdown preservando formato
2. Usar regex o búsquedas precisas en texto plano
3. Convertir de vuelta a Word con pandoc

### Fase 3: Iteraciones
- Hasta 5 iteraciones para refinar el proceso
- Ajustar patrones de búsqueda y templates

## Ventajas Potenciales

- Markdown es texto plano → más fácil de manipular con precisión
- Pandoc preserva formato con --reference-doc
- No dependemos de servidor MCP externo
- Control total sobre el proceso de conversión

## Desventajas Potenciales

- Pérdida de formato en conversión Word → MD → Word
- Tablas complejas pueden no preservarse bien
- Imágenes y formato avanzado pueden perderse

## Criterio de Viabilidad

Si la conversión Word → Markdown → Word preserva:
- ✅ Estructura de tablas de 2 columnas
- ✅ Formato de celdas y espaciado
- ✅ Imágenes/logos

Entonces pandoc es viable para este caso de uso.

## Resultados

- `ANEXOS_ECO.md`: Conversión inicial a Markdown
- `ANEXOS_ECO_modificado.md`: Markdown con datos rellenados
- `ANEXOS_ECO_rellenado_iter1.docx`: Primera conversión de vuelta a Word
- `analisis_viabilidad.md`: Documento de análisis de viabilidad
