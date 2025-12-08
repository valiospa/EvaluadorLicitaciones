# Subagent 1: Optimización MCP Word Server

## Objetivo

Optimizar el uso de herramientas del MCP Word Server para conseguir rellenados precisos sin redundancias.

## Estrategia

Mejorar el prompt del agente enfocándose en:

1. **Análisis de estructura de tablas**: Identificar correctamente las celdas de dos columnas
2. **Patrones de reemplazo ultra-específicos**: Usar contexto amplio antes y después
3. **Verificación inmediata**: Validar después de CADA reemplazo individual
4. **Detección de celdas adyacentes**: No reemplazar dentro de la misma celda sino en la celda siguiente

## Iteraciones

### Iteración 1: Prompt inicial mejorado
- Enfoque: Añadir instrucciones específicas para identificar estructura de tabla
- Cambios: Prompt con análisis detallado de celdas antes de reemplazo

### Iteración 2 (si es necesario)
- Basada en resultados de iteración 1

### Iteración 3 (si es necesario)
- Última iteración antes de declarar experimento terminado

## Resultados

- `ANEXOS_ECO_rellenado_iter1.docx`: Resultado primera iteración
- `ANEXOS_ECO_rellenado_iter2.docx`: Resultado segunda iteración (si aplica)
- `ANEXOS_ECO_rellenado_iter3.docx`: Resultado tercera iteración (si aplica)

## Evaluación

Para cada iteración, verificar:
- ✅ RUT aparece exactamente 1 vez
- ✅ "VALOR TOTAL BRUTO" sin modificar
- ✅ Datos en columnas correctas
- ✅ No hay redundancias
