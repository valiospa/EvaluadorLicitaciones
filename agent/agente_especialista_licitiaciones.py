from google.adk.agents import SequentialAgent

from agent.agente_analizador_licitaciones import agente_analizador_licitaciones
from agent.agente_evaluador_oferta import agente_evaluador_oferta
from agent.agente_generador_formularios import agente_generador_formularios

agente_especialista_licitaciones = None
try:
    agente_especialista_licitaciones = SequentialAgent(
        name="agente_especialista_licitaciones",
        sub_agents=[
            agente_analizador_licitaciones,
            agente_evaluador_oferta,
            agente_generador_formularios,
        ],
        description="""
        Agente especializado en ejecutar un pipeline de análisis de licitaciones y evaluar licitaciones.
        """
    )
except Exception as e:
    print(f"Error al inicializar el agente: {e}")

