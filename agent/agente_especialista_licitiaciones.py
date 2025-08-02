from typing import Optional
from google.adk.agents import SequentialAgent
from google.adk.agents.callback_context import CallbackContext
from google.genai import types

from agent.agente_analizador_licitaciones import agente_analizador_licitaciones
from agent.agente_evaluador_oferta import agente_evaluador_oferta

def agregar_instrucciones_finales(ctx: CallbackContext) -> Optional[types.Content]:
    return types.Content(
        parts=[types.Part(text=
        """
        A partir de este punto es posible:
        - Evaluar y adaptar Curriculums
        - Generar formularios adjuntos de la licitación
        """)],
        role="model",
    )

agente_especialista_licitaciones = None
nombre_agente = "agente_especialista_licitaciones"
try:
    agente_especialista_licitaciones = SequentialAgent(
        name=nombre_agente,
        sub_agents=[
            agente_analizador_licitaciones,
            agente_evaluador_oferta,
        ],
        description="""
        Agente especializado en ejecutar un pipeline de análisis de licitaciones y evaluar licitaciones.
        """,
        after_agent_callback=agregar_instrucciones_finales,
    )
except Exception as e:
    print(f"Error al inicializar el agente ({nombre_agente}): {e}")

