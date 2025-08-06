from google.adk.agents import SequentialAgent

from agent.agente_generador_requerimientos_tecnicos import agente_generador_requerimientos_tecnicos
from agent.agente_generador_cvs import agente_generador_cvs
from agent.agente_evaluador_cvs import agente_evaluador_cvs
from agent.agente_renderizador_cvs_descargables import agente_renderizador_cvs_descargables

agente_especialista_cvs = None
nombre_agente = "agente_especialista_cvs"
try:
    agente_especialista_cvs = SequentialAgent(
        name=nombre_agente,
        sub_agents=[
            agente_generador_cvs,
            agente_generador_requerimientos_tecnicos,
            agente_evaluador_cvs,
            agente_renderizador_cvs_descargables,
        ],
        description="""
        Agente especializado en ejecutar un pipeline de análisis y evaluación de curriculums para determinar si cumplen con los requerimientos tecnicos de la licitación, además de generar una versión resumida y adaptada de los curriculums a un formato estandarizado de Valio.
        """
    )
except Exception as e:
    print(f"Error al inicializar el agente ({nombre_agente}): {e}")

