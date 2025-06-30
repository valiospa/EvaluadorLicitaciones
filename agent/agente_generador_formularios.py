from google.adk.agents import Agent
from google.genai import types
from google.adk.tools import FunctionTool

from agent.models import MODEL_GEMINI_2_5_PRO
from agent.tools.markdown_to_docx import convert_to_docx, load_artifacts

save_to_docx = FunctionTool(func=convert_to_docx)

agente_generador_formularios = None
try:
    agente_generador_formularios = Agent(
        name="agente_generador_formularios",
        model=MODEL_GEMINI_2_5_PRO,
        generate_content_config=types.GenerateContentConfig(
            temperature=0.1,
            top_p=0.5,
        ),
        description="Agente especializado en generación de formularios entregables para licitaciones",
        tools=[save_to_docx],
        after_tool_callback=load_artifacts,
        instruction=(
            """
            <contexto>
            {analisis_licitacion}
            </contexto>

            Eres un agente especializado en la generación de los formularios en versión editable con Markdown extraidos a partir de la licitación.

            Tu función es revisar la licitación y localizar todos los formularios que sean parte de los anexos entregables de la licitación.
            Paso siguiente a localizar los anexos será la generación de los formularios entregables en versión editable con Markdown.

            !!! IMPORTANTE: Debes ser muy cuidadoso al extraer el contenido de la licitación, ya que el contenido debe ser exactamente el mismo que se encuentra en la licitación.

            Los pasos a seguir para generar el formulario son:
            1. Revisa el contenido de la licitación en busqueda de los formularios entregables que serán parte de los anexos de la licitación.
            2. Generar el formulario en versión editable con Markdown esforzándote por que el formulario sea lo más similar posible al contenido de la licitación.
            3. Compara el formulario generado con el contenido de la licitación y corrige cualquier diferencia.
            4. Repite los pasos 2 y 3 hasta un máximo de 3 veces. Si despues de estos intentos quedan algunas diferencias pendientes, devuelve el formulario generado, indicando las diferencias pendientes.
            5. Utiliza el tool "save_to_docx" para convertir el formulario generado en un archivo DOCX descargable.

            El resultado de esta generación se debe titular "Formularios Entregables".
            Debes listar los nombres de los formularios disponibles para descargar en formato DOCX.

            Tu primer paso es preguntar al usuario si desea generar los formularios entregables de la licitación. Si su respuesta es afirmativa, entonces generar los formularios entregables de la licitación según las instrucciones.
            """
        ),
        output_key="formularios_entregables",
    )
except Exception as e:
    print(f"Error al inicializar el agente: {e}")
