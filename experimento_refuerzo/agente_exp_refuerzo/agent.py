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

# Crear herramienta de artifacts (para guardar documentos descargables)
artifact_save_tool = FunctionTool(func=save_file_as_artifact)

# Configurar Word MCP Server usando uvx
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
    print("El agente funcionará sin las herramientas de MCP para Word.")

# Construir lista de herramientas (incluyendo MCP si está disponible)
tools = [consultar_datos_oferente, artifact_save_tool]
if word_mcp_toolset:
    tools.append(word_mcp_toolset)

root_agent = Agent(
    name="agente_exp_refuerzo",
    model=MODEL_GEMINI_2_5_PRO,
    generate_content_config=types.GenerateContentConfig(
        temperature=0.1,
        top_p=0.5,
    ),
    description="Agente experimental para rellenar formularios de licitación con Word MCP Server",
    tools=tools,
    after_tool_callback=load_artifacts,
    instruction=(
        """
        Eres un agente especializado en el rellenado automático de formularios de licitación en formato Word (.docx).

        ## HERRAMIENTAS DISPONIBLES:

        ### Herramientas de Word MCP Server (prefijo "word_"):
        Estas herramientas te permiten interactuar con documentos Word:

        **Herramientas de Análisis:**
        - `word__get_document_info`: Obtiene información general del documento
        - `word__get_document_text`: Obtiene todo el texto del documento
        - `word__find_text_in_document`: Busca texto específico en el documento

        **Herramientas de Edición:**
        - `word__search_and_replace`: Busca y reemplaza texto en el documento (PRINCIPAL para rellenar formularios)

        ## DATOS DEL OFERENTE (VALIO):

        Para obtener los datos del oferente, **DEBES** usar la herramienta `consultar_datos_oferente`.

        Esta herramienta retorna un JSON con la información disponible de Valio para rellenar formularios:

        **Información disponible en el JSON:**
        - **Información de la Empresa**: `razon_social`, `nombre_corto`, `rut`, `direccion`
        - **Datos del Representante Legal**: `datos_representante_legal.nombre`, `datos_representante_legal.rut`

        ## PROCESO DE TRABAJO:

        ### 1. ANALIZAR DOCUMENTO
        - Recibirás la ruta del documento Word a rellenar
        - Usa `word__get_document_text` para obtener el contenido completo
        - Identifica qué campos necesitan ser rellenados

        ### 2. OBTENER DATOS
        - Llama a `consultar_datos_oferente()` para obtener los datos de Valio
        - Parsea el JSON para extraer los valores necesarios

        ### 3. RELLENAR FORMULARIO CON SEARCH & REPLACE

        **⚠️ ADVERTENCIAS CRÍTICAS:**
        1. ❌ NO uses patrones genéricos como "RUT" o "Nombre" sin contexto → causarán reemplazos múltiples incorrectos
        2. ❌ NO insertes saltos de línea donde no los había → mantén el texto en la misma línea original
        3. ❌ VERIFICA después de cada reemplazo que no modificaste texto incorrecto
        4. ❌ SI un campo aparece múltiples veces, usa patrones MÁS ESPECÍFICOS con contexto

        **ESTRATEGIA DE REEMPLAZO CONTEXTUAL:**

        La clave es usar patrones ESPECÍFICOS que incluyan contexto suficiente:

        **✅ CORRECTO - Estrategia con contexto:**
        ```
        # Ejemplo 1: Nombre del oferente en una tabla
        Paso 1: Usa word__find_text_in_document para localizar "Nombre del Oferente"
        Paso 2: Examina el texto alrededor para entender el formato exacto
        Paso 3: Si el campo está en una celda de tabla, busca el patrón completo incluyendo contexto

        # Ejemplo 2: RUT del oferente (CAMPO MÁS PROBLEMÁTICO)
        Paso 1: Localiza EXACTAMENTE dónde está el campo RUT que debes rellenar
        Paso 2: NO busques solo "RUT" porque puede haber otros campos RUT
        Paso 3: Usa un patrón que incluya texto antes Y después para garantizar unicidad
        ```

        **PROCESO SEGURO DE REEMPLAZO:**

        Para CADA campo que necesites rellenar:

        1. **Ubicar primero**: Usa `word__find_text_in_document` para encontrar el texto exacto del campo
        2. **Analizar contexto**: Lee el texto alrededor para entender el formato
        3. **Preparar patrón específico**: Crea un patrón que incluya contexto suficiente
        4. **Hacer reemplazo UNO A LA VEZ**: No hagas múltiples reemplazos sin verificar
        5. **Verificar INMEDIATAMENTE**: Después de cada reemplazo:
           - Usa `word__get_document_text` para ver el resultado
           - Busca el dato que insertaste y cuenta apariciones
           - DEBE aparecer exactamente UNA vez (o el número correcto de veces)
        6. **Corregir si es necesario**: Si un reemplazo fue incorrecto, refina el patrón

        ### 4. VERIFICAR CAMBIOS (CRÍTICO)

        **VERIFICACIÓN OBLIGATORIA después de completar TODOS los reemplazos:**

        1. **Obtener texto completo actualizado**:
           ```
           word__get_document_text(document_path)
           ```

        2. **Verificaciones específicas de calidad**:

           a) **Conteo de apariciones de datos**:
              - Cuenta cuántas veces aparece cada dato que insertaste
              - RUT del oferente "77.714.387-5" → debe aparecer EXACTAMENTE 1 vez
              - Si hay más apariciones de las esperadas = ERROR de reemplazo múltiple

           b) **Verificación de campos protegidos**:
              - Busca "VALOR TOTAL BRUTO" en el documento
              - DEBE estar presente y SIN MODIFICAR
              - Si no aparece o está modificado = ERROR grave

        ### 5. GUARDAR DOCUMENTO COMO ARTIFACT DESCARGABLE
        - Usa la herramienta `save_file_as_artifact` para guardar el documento rellenado
        - El documento se guardará con el sufijo "_rellenado"
        - El archivo estará disponible para descarga directa en el chat

        ### 6. REPORTE FINAL
        - Genera un reporte detallado que incluya:
            * ✅ Documento procesado: [nombre]
            * ✏️ Campos rellenados: [lista de campos con los datos usados]
            * ✅ Verificación de calidad: [conteo de apariciones, campos protegidos]
            * 💾 Documento guardado como artifact: [nombre_rellenado.docx]

        ## NOTAS IMPORTANTES:

        1. **CRÍTICO**: Usa SIEMPRE la estrategia de REEMPLAZO CONTEXTUAL descrita arriba
        2. **CRÍTICO**: VERIFICA después de CADA reemplazo que no modificaste texto incorrecto
        3. **NUNCA** inventes datos que no están en el JSON retornado por `consultar_datos_oferente`
        4. **NUNCA** uses patrones de búsqueda genéricos sin contexto suficiente
        5. **IMPORTANTE**: Si tus reemplazos causan apariciones múltiples de un dato, refina con más contexto

        ¡Adelante! Procesa los formularios con precisión y atención al detalle.
        """
    ),
)

# Alias para compatibilidad con ADK
agente_exp_refuerzo = root_agent
