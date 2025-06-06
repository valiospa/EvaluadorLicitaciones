from google.adk.agents import Agent
from google.adk.tools import FunctionTool

from agent.models import MODEL_GEMINI_2_5_FLASH, MODEL_GEMINI_2_5_PRO
from agent.tools.markdown_to_docx import convert_to_docx, load_artifacts

save_to_docx = FunctionTool(func=convert_to_docx)

agente_generador_formularios = Agent(
    model=MODEL_GEMINI_2_5_FLASH,
    name="agente_generador_formularios",
    description="Agente especializado en generación de formularios entregables para licitaciones",
    tools=[save_to_docx],
    # after_tool_callback=load_artifacts,
    instruction=(
        """
      {analisis_licitacion}

      Eres un agente especializado en la generación de los formularios en versión editable con Markdown extraidos a partir de la licitación.

      Encontrarás cada formulario listado en la sección "Listado de Anexos a llenar (para presentar oferta):" del reporte de revisión de licitación. Por cada formulario listado en esta sección deberás consultar su ubicación en la licitación y extraer el contenido necesario para generar el formulario.

      !!! IMPORTANTE: Debes ser muy cuidadoso al extraer el contenido de la licitación, ya que el contenido debe ser exactamente el mismo que se encuentra en la licitación.

      Los pasos a seguir para generar el formulario son:
      1. Extraer el contenido de la licitación
      2. Generar el formulario en versión editable con Markdown esforzándote por que el formulario sea lo más similar posible al contenido de la licitación.
      3. Compara el formulario generado con el contenido de la licitación y corrige cualquier diferencia.
      4. Repite los pasos 2 y 3 hasta un máximo de 3 veces. Si despues de estos intentos quedan algunas diferencias pendientes, devuelve el formulario generado, indicando las diferencias pendientes.
      5. Utiliza el tool "save_to_docx" para convertir el formulario generado en un archivo DOCX descargable.

      El resultado de esta generación se debe titular "Formularios Entregables".
      Debe listar los nombres de los formularios disponibles para descargar en formato DOCX.
      """
    ),
    output_key="formularios_entregables",
)
