# Subagent 3: Herramientas Custom sin MCP

## Objetivo

Crear herramientas especializadas en Python para rellenar documentos Word directamente, sin depender de MCP o pandoc.

## Estrategia

### Bibliotecas a Usar

1. **python-docx**: Biblioteca estándar para manipular documentos Word
   - Acceso directo a tablas, celdas, párrafos
   - Control total sobre el contenido
   - No requiere servidores externos

### Ventajas

- ✅ Control total sobre la manipulación del documento
- ✅ Acceso directo a estructura de tablas y celdas
- ✅ No dependemos de conversiones que pierdan formato
- ✅ Código Python simple y directo
- ✅ Fácil de depurar y probar

### Approach

#### Fase 1: Análisis de Estructura
1. Abrir documento con python-docx
2. Iterar sobre todas las tablas
3. Identificar celdas por contenido de texto
4. Mapear ubicación exacta de campos a rellenar

#### Fase 2: Rellenado Preciso
1. Para cada tabla, identificar el patrón:
   - Tabla de 2 columnas: [Etiqueta] | [Valor]
   - Buscar celda que contiene "Nombre del Oferente"
   - Obtener celda adyacente (misma fila, columna siguiente)
   - Insertar valor en celda adyacente

2. Preservar formato:
   - No modificar estilo de celda
   - No alterar celdas que no deben cambiar

#### Fase 3: Verificación
1. Leer documento modificado
2. Verificar que datos están en celdas correctas
3. Contar apariciones de cada dato
4. Confirmar que no hay redundancias

### Implementación

Crear herramientas:

1. `analizar_estructura_documento()`: Analiza y mapea todas las tablas
2. `rellenar_tabla_2_columnas()`: Rellena tablas clave-valor
3. `rellenar_celda_especifica()`: Rellena una celda por coordenadas
4. `verificar_documento()`: Verifica calidad del rellenado

## Ventajas Esperadas sobre Otros Enfoques

vs MCP Server:
- Mayor precisión al identificar celdas específicas
- No depende de búsqueda/reemplazo textual ambigua
- Control directo sobre estructura de tablas

vs Pandoc:
- No hay pérdida de formato en conversiones
- Acceso directo a celdas individuales
- No requiere manipulación de Markdown

## Criterios de Éxito

- ✅ RUT aparece exactamente 1 vez
- ✅ Datos en celdas correctas (no en etiquetas)
- ✅ Formato preservado al 100%
- ✅ "VALOR TOTAL BRUTO" intacto
- ✅ Proceso determinístico y repetible

## Resultados

- `ANEXOS_ECO_rellenado_iter1.docx`: Primera iteración
- `ANEXOS_ECO_rellenado_iter2.docx`: Segunda iteración (si necesaria)
- ...hasta iter5

## Iteraciones

Hasta 5 iteraciones para refinar la herramienta custom.
