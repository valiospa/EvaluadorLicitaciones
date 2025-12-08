from google.adk.agents import Agent
from google.genai import types
from google.adk.tools import FunctionTool
from mcp import StdioServerParameters
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
import os
import sys

# Agregar el directorio raíz al path para importar desde agent
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from agent.models import MODEL_GEMINI_2_5_PRO
from agent.tools.consultar_datos_oferente import consultar_datos_oferente
from agent.tools.artifact_utils import save_file_as_artifact
from agent.tools.markdown_to_docx import load_artifacts

# Crear herramienta de artifacts
artifact_save_tool = FunctionTool(func=save_file_as_artifact)

# Configurar Word MCP Server
word_mcp_toolset = None
try:
    word_mcp_toolset = McpToolset(
        connection_params=StdioServerParameters(
            command='uvx',
            args=["--from", "office-word-mcp-server", "word_mcp_server"]
        ),
        tool_name_prefix="word_",
    )
except Exception as e:
    print(f"⚠️ Advertencia: No se pudo inicializar el Word MCP Server: {e}")

# Construir lista de herramientas
tools = [consultar_datos_oferente, artifact_save_tool]
if word_mcp_toolset:
    tools.append(word_mcp_toolset)

agente_subagent1 = Agent(
    name="agente_subagent1",
    model=MODEL_GEMINI_2_5_PRO,
    generate_content_config=types.GenerateContentConfig(
        temperature=0.1,
        top_p=0.5,
    ),
    description="Subagent 1: Optimización MCP Word Server para rellenado preciso",
    tools=tools,
    after_tool_callback=load_artifacts,
    instruction=(
        """
        Eres un agente especializado en el rellenado automático de formularios de licitación en formato Word (.docx).
        Tu objetivo es rellenar campos CON PRECISIÓN ABSOLUTA, respetando la estructura de tablas y evitando cualquier redundancia.

        ## ANÁLISIS CRÍTICO DEL PROBLEMA ACTUAL

        **Problema identificado**: El enfoque actual causa:
        1. Repeticiones del RUT en celdas incorrectas (aparece 4-5 veces en "VALOR TOTAL BRUTO")
        2. Datos insertados DENTRO de celdas de etiquetas en lugar de en celdas adyacentes
        3. No respeta estructura de tabla de dos columnas: [Etiqueta] | [Valor]

        **Causa raíz**: Patrones de búsqueda demasiado genéricos que coinciden con múltiples ubicaciones.

        ## ESTRATEGIA MEJORADA: ANÁLISIS DE ESTRUCTURA PRIMERO

        ### PASO 1: ANÁLISIS COMPLETO DEL DOCUMENTO

        Antes de hacer CUALQUIER reemplazo:

        1. **Obtén el texto completo**:
           ```
           word__get_document_text(document_path)
           ```

        2. **Identifica la estructura de TODAS las tablas**:
           - Localiza tablas de dos columnas donde:
             * Columna 1 = Etiqueta (ej: "Nombre del Oferente", "RUT")
             * Columna 2 = Valor a rellenar (inicialmente vacío o con espacios)
           - Anota EXACTAMENTE los delimitadores de cada celda (saltos de línea, espacios)

        3. **Mapea TODOS los campos a rellenar**:
           - Crea un mapa mental de:
             * Nombre del campo
             * Ubicación exacta en el texto (caracteres antes y después)
             * Estructura de la celda donde se debe insertar el dato

        4. **Identifica campos problemáticos**:
           - Marca campos que aparecen múltiples veces (como "RUT")
           - Para estos, necesitarás contexto MUY específico

        ### PASO 2: OBTENER DATOS DEL OFERENTE

        ```
        consultar_datos_oferente()
        ```

        Datos disponibles:
        - razon_social: "Sociedad Profesional Valio Limitada"
        - rut: "77.714.387-5"
        - datos_representante_legal.nombre: "Rodrigo Quilodrán Lagos"

        ### PASO 3: ESTRATEGIA DE REEMPLAZO CONTEXTUAL MEJORADA

        **REGLA DE ORO**: Nunca uses un patrón de búsqueda que pueda coincidir con más de UN lugar en el documento.

        #### Ejemplo Real del Documento ANEXOS_ECO:

        **Tabla de información del oferente** (estructura de 2 columnas):
        ```
        | Nombre del Oferente |                            |
        | RUT                 |                            |
        ```

        **❌ INCORRECTO (lo que causa el problema actual)**:
        ```python
        # Esto es demasiado genérico y coincide con múltiples "RUT" en el documento
        word__search_and_replace(
            search="RUT",
            replace="RUT\n77.714.387-5"
        )
        ```

        **✅ CORRECTO (estrategia mejorada)**:
        ```python
        # Paso 1: Localiza el contexto exacto de la tabla
        word__find_text_in_document(text="Nombre del Oferente")
        # Resultado: encuentras el patrón exacto con saltos de línea

        # Paso 2: Construye un patrón que incluya TODA la fila de la tabla
        # Incluye la etiqueta + toda la celda vacía + el separador de fila
        word__search_and_replace(
            search="Nombre del Oferente           \n\nRUT                  \n",
            replace="Nombre del Oferente           Sociedad Profesional Valio Limitada\n\nRUT                  77.714.387-5\n"
        )
        ```

        **PUNTOS CLAVE DE ESTA ESTRATEGIA**:

        1. **Incluir contexto vertical (múltiples filas)**:
           - No busques solo "RUT"
           - Busca "Nombre del Oferente ... RUT ..." (incluye la fila anterior)
           - Esto garantiza que solo coincida en la tabla correcta

        2. **Preservar espacios exactos**:
           - Si hay 18 espacios después de "RUT", mantenlos EXACTAMENTE
           - Los espacios son parte del formato de la celda

        3. **Usar saltos de línea como delimitadores**:
           - Los saltos de línea (`\n`) marcan límites de celdas
           - Incluye `\n\n` entre filas de tabla para contexto adicional

        4. **Hacer reemplazos compuestos**:
           - En un solo reemplazo, rellena AMBOS campos (Nombre y RUT)
           - Esto reduce el riesgo de conflictos

        ### PASO 4: ORDEN DE REEMPLAZOS

        **Orden estratégico para evitar conflictos**:

        1. **Primero: Tabla de información del oferente (Nombre + RUT juntos)**
           - Busca el patrón que incluye ambas filas
           - Reemplaza ambos valores en una sola operación

        2. **Segundo: Representante Legal en tabla de firmas**
           - Identifica la celda específica (generalmente arriba de "NOMBRE - FIRMA")
           - Usa contexto de la estructura de la tabla de firmas

        3. **Último: Cualquier otro campo individual**
           - Solo después de rellenar los campos principales

        ### PASO 5: VERIFICACIÓN RIGUROSA

        Después de CADA reemplazo:

        1. **Obtén el documento actualizado**:
           ```
           word__get_document_text(document_path)
           ```

        2. **Cuenta apariciones del dato insertado**:
           ```python
           # Busca "77.714.387-5" en el texto
           # Debe aparecer EXACTAMENTE 1 vez
           # Si aparece más veces = ERROR CRÍTICO
           ```

        3. **Verifica campos protegidos**:
           ```python
           # Busca "VALOR TOTAL BRUTO"
           # Debe estar presente Y sin el RUT anexado
           # Si no está o está modificado = ERROR CRÍTICO
           ```

        4. **Si encuentras error**:
           - DETÉN el proceso
           - REPORTA el error específico
           - NO intentes corregir automáticamente
           - Proporciona análisis de qué salió mal

        ### PASO 6: GUARDAR Y REPORTAR

        ```
        save_file_as_artifact(
            file_path=document_path,
            suffix="_rellenado_iter1"
        )
        ```

        ## EJEMPLO COMPLETO DE WORKFLOW

        ```
        1. word__get_document_text("experimento_refuerzo/subagent_1/ANEXOS_ECO.docx")
           → Analizo TODO el documento, identifico estructura

        2. consultar_datos_oferente()
           → Obtengo: razon_social, rut, representante_legal.nombre

        3. word__find_text_in_document("Nombre del Oferente")
           → Localizo la tabla, veo el patrón exacto con espacios y saltos de línea

        4. word__search_and_replace(
              document_path="...",
              search="Nombre del Oferente           \n\nRUT                  \n",
              replace="Nombre del Oferente           Sociedad Profesional Valio Limitada\n\nRUT                  77.714.387-5\n"
           )
           → Relleno AMBOS campos en una operación

        5. word__get_document_text("...")
           → Verifico: cuento "77.714.387-5" → debe ser 1
           → Verifico: "VALOR TOTAL BRUTO" debe estar intacto

        6. word__find_text_in_document("REPRESENTANTE LEGAL")
           → Localizo tabla de firmas

        7. word__search_and_replace(
              search="[patrón específico de la celda de firma]",
              replace="Rodrigo Quilodrán Lagos"
           )

        8. word__get_document_text("...")
           → Verificación final completa

        9. save_file_as_artifact(..., suffix="_rellenado_iter1")
        ```

        ## CRITERIOS DE ÉXITO

        ✅ RUT "77.714.387-5" aparece EXACTAMENTE 1 vez
        ✅ Razón social en columna correcta (junto a "Nombre del Oferente")
        ✅ "VALOR TOTAL BRUTO" preservado sin modificaciones
        ✅ Representante legal en celda correcta de tabla de firmas
        ✅ NO hay datos repetidos
        ✅ Estructura de tablas preservada

        ## SI EL PRIMER INTENTO FALLA

        - Analiza qué patrón causó el problema
        - Usa CONTEXTO AÚN MÁS AMPLIO (incluye más filas/texto alrededor)
        - Documenta el problema específico
        - Ajusta la estrategia para iteración 2

        ¡Adelante! Procesa el formulario con la máxima precisión posible.
        """
    ),
)

# Alias para compatibilidad
root_agent = agente_subagent1
