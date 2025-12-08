# Experimento de Refuerzo: Optimización de Rellenado de Formularios

Este directorio contiene experimentos para optimizar el proceso de rellenado automático de formularios de licitación en formato Word.

## Objetivo

Mejorar la calidad del rellenado de formularios eliminando:
- **Redundancias**: Repeticiones incorrectas de datos (ej: RUT repetido múltiples veces)
- **Errores de formato**: Datos insertados en celdas incorrectas
- **Pérdida de estructura**: No respetar la estructura de tablas de dos columnas

## Estructura

- **ANEXOS_ECO.docx**: Documento original sin rellenar (referencia)
- **ANEXOS_ECO_rellenado_correcto.docx**: Resultado esperado (gold standard)
- **agente_exp_refuerzo/**: Agente base con funcionalidad completa del rellenador
- **subagent_1/**: Experimentos con optimización MCP Word server
- **subagent_2/**: Experimentos con pandoc como herramienta alternativa
- **subagent_3/**: Experimentos con herramientas custom sin MCP

## Problemas Identificados en Versión Actual

Del análisis de `/Users/jarois/Downloads/ANEXOS_ECO_rellenado.docx`:

1. **Redundancia crítica**: El RUT "77.714.387-5" se repite 4-5 veces en la celda "VALOR TOTAL BRUTO"
2. **Formato incorrecto**: Los datos se insertan DENTRO de las celdas de etiquetas en lugar de en celdas adyacentes
3. **Estructura de tabla no respetada**: No se respeta la estructura de dos columnas (etiqueta | valor)

## Resultado Correcto Esperado

- "Sociedad Profesional Valio Limitada" debe ir en la segunda columna, frente a "Nombre del Oferente"
- "77.714.387-5" debe ir en la segunda columna, frente a "RUT"
- "Rodrigo Quilodrán Lagos" debe ir en la primera celda de la tabla de firmas
- NO debe haber repeticiones del RUT en otras celdas

## Estrategia de Experimentación

### Experimento Base
- Usar la configuración actual del agente rellenador
- Ejecutar y documentar resultado
- Establecer línea base para comparación

### Subagent 1: Optimización MCP Word Server
- **Objetivo**: Mejorar el uso de herramientas MCP para reemplazos contextuales
- **Estrategia**: Iterar prompts y patrones de búsqueda/reemplazo
- **Criterio de éxito**: Resultado igual o muy similar al documento correcto
- **Límite**: 3 iteraciones

### Subagent 2: Investigación con Pandoc
- **Objetivo**: Evaluar si pandoc es mejor herramienta que MCP para este caso
- **Estrategia**: Probar conversión Markdown → Word con templates
- **Criterio de éxito**: Resultado igual o muy similar al documento correcto
- **Límite**: 5 iteraciones

### Subagent 3: Herramientas Custom sin MCP
- **Objetivo**: Crear herramientas especializadas para rellenar Word docs
- **Estrategia**: Usar python-docx u otras librerías directamente
- **Criterio de éxito**: Resultado igual o muy similar al documento correcto
- **Límite**: 5 iteraciones

## Criterios de Detención

- ✅ Resultado alcanza calidad del documento correcto
- ⚠️ No hay mejora después de N iteraciones (varía por subagent)
- 🛑 Se detecta bloqueante o loop infinito

## Ejecución

Para ejecutar el experimento base:

```bash
cd experimento_refuerzo
uv run adk web --session_service_uri=sqlite:///sessions_exp.sqlite
```

## Evaluación de Resultados

Cada experimento genera:
1. Documento rellenado (ANEXOS_ECO_rellenado_[variante].docx)
2. Reporte de verificación (conteo de apariciones, campos protegidos)
3. Análisis de diferencias vs documento correcto
4. Documentación de prompts e iteraciones

## Comparación Final

Al finalizar todos los experimentos:
1. Comparar los 3 resultados finales
2. Seleccionar el enfoque más efectivo
3. Documentar lecciones aprendidas
4. Actualizar agente principal con mejor estrategia
