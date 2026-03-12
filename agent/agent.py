from typing import Optional
from google.adk.agents import Agent
from google.adk.agents.callback_context import CallbackContext
from google.genai import types

from agent.agente_conversador import agente_conversador
from agent.agente_especialista_cvs import agente_especialista_cvs
from agent.agente_especialista_licitiaciones import agente_especialista_licitaciones
from agent.agente_generador_formularios import agente_generador_formularios
from agent.agente_rellenador_formularios import agente_rellenador_formularios
from agent.agente_rellenador_experiencia_equipo import agente_rellenador_experiencia_equipo
from agent.models import MODEL_GEMINI_2_5_FLASH_LITE
from agent.tools.docx_to_markdown_callback import convertir_docx_a_markdown_callback

def inicializar_estado(callback_context: CallbackContext) -> Optional[types.Content]:
    state = callback_context.state
    if state is None or "licitacion_cargada" not in state or "licitacion_evaluada" not in state:
        callback_context.state["licitacion_cargada"] = False
        callback_context.state["licitacion_evaluada"] = False
    return None

root_agent = None
nombre_agent= "agente_orquestador"
try:
    root_agent = Agent(
        name=nombre_agent,
        model=MODEL_GEMINI_2_5_FLASH_LITE,
        generate_content_config=types.GenerateContentConfig(
            temperature=0.1,
        ),
        sub_agents=[
            agente_especialista_licitaciones,
            agente_conversador,
            agente_generador_formularios,
            agente_rellenador_formularios,
            agente_rellenador_experiencia_equipo,
            agente_especialista_cvs,
        ],
        description="Agente orquestador encargado de la ejecución de los agentes especializados.",
        # TODO: Revisar casos donde falla con licitaciones validas
        # before_model_callback=convertir_docx_a_markdown_callback,
        instruction="""
        Eres un Asistente Orquestador encargado de la ejecución de los agentes especializados. Delega las tareas de la siguiente manera:
        - agente_especialista_licitaciones: Análisis y evaluación de licitaciones.
        - agente_generador_formularios: Generación de formularios anexos de la licitación como archivos descargables en formato DOCX.
        - agente_rellenador_formularios: Rellenado automático de formularios de licitación con datos del oferente (Valio). Usar cuando el usuario proporcione un documento Word en Google Drive que debe ser completado con información de la empresa.
        - agente_rellenador_experiencia_equipo: Rellenado de formularios de experiencia del equipo de trabajo usando CVs generados previamente. Usar cuando el usuario solicite completar formularios de perfiles profesionales o experiencia de equipo.
        - agente_especialista_cvs: Evaluación de curriculums basadonse en los requerimientos tecnicos de la licitación.
        - agente_conversador: Atender cualquier solicitud del usuario que no pueda ser delegada a los agentes especializados.

        !!!IMPORTANTE. No respondas ninguna pregunta o solicitud del usuario, solo limitate a delegar a otro agente según el requerimiento.

        !!!IMPORTANTE. No es necesario que anuncies que transferirás el control a otro agente.
        """,
    )
except Exception as e:
    print(f"Error al inicializar el agente ({nombre_agent}): {e}")
