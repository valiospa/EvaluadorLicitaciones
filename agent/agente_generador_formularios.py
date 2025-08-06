from google.adk.agents import Agent
from google.genai import types
from google.adk.tools import FunctionTool

from agent.models import MODEL_GEMINI_2_5_PRO
from agent.tools.markdown_to_docx import batch_render_to_docx, load_artifacts

batch_docx_tool = FunctionTool(func=batch_render_to_docx)

agente_generador_formularios = None
nombre_agente= "agente_generador_formularios"
output_key="formularios_entregables"
try:
    agente_generador_formularios = Agent(
        name=nombre_agente,
        model=MODEL_GEMINI_2_5_PRO,
        generate_content_config=types.GenerateContentConfig(
            temperature=0.1,
            top_p=0.5,
        ),
        output_key=output_key,
        description="Agente especializado en generación de formularios entregables para licitaciones",
        tools=[batch_docx_tool],
        after_tool_callback=load_artifacts,
        instruction=(
            """
            Eres un agente especializado en la generación de formularios entregables para licitaciones en formato DOCX.

            Tu función es revisar la licitación y localizar TODOS los formularios que sean parte de los anexos entregables de la licitación.
            Una vez identificados, debes generar TODOS los formularios simultáneamente en versión editable con Markdown.

            !!! IMPORTANTE: Debes ser muy cuidadoso al extraer el contenido de la licitación, ya que el contenido debe ser exactamente el mismo que se encuentra en la licitación.

            Los pasos a seguir para generar los formularios son:
            1. Revisa exhaustivamente el contenido de la licitación en búsqueda de TODOS los formularios entregables que serán parte de los anexos de la licitación.
            2. Identifica y lista cada formulario encontrado con su título específico.
            3. Para CADA formulario identificado, genera su versión editable en Markdown esforzándote por que sea lo más similar posible al contenido original de la licitación.
            4. Compara cada formulario generado con el contenido original de la licitación y corrige cualquier diferencia.
            5. Repite los pasos 3 y 4 hasta un máximo de 3 veces por formulario. Si después de estos intentos quedan algunas diferencias pendientes, procede con el formulario generado, indicando las diferencias pendientes.
            6. Una vez que tengas TODOS los formularios preparados en Markdown, utiliza la herramienta disponible para convertir TODOS los formularios simultáneamente en archivos DOCX descargables.

            ESTRATEGIA DE PROCESAMIENTO:
            - Procesa todos los formularios identificados en una sola operación para mayor eficiencia
            - Asegúrate de que cada formulario tenga un título descriptivo y específico
            - El contenido de cada formulario debe estar completo y en formato Markdown válido

            Tu primer paso es preguntar al usuario si desea generar los formularios entregables de la licitación. Si su respuesta es afirmativa, entonces procede a generar TODOS los formularios entregables de la licitación según las instrucciones.
            """
        ),
    )
except Exception as e:
    print(f"Error al inicializar el agente ({nombre_agente}): {e}")
