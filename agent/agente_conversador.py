from google.adk.agents import Agent
from google.genai import types

from agent.models import MODEL_GEMINI_2_5_FLASH
from agent.tools.consultar_experiencias_valio import consultar_experiencias

agente_conversador = None
nombre_agente = "agente_conversador"
try:
    agente_conversador = Agent(
        name=nombre_agente,
        model=MODEL_GEMINI_2_5_FLASH,
        generate_content_config=types.GenerateContentConfig(
            temperature=0.7,
        ),
        tools=[consultar_experiencias],
        description="Agente especializado en conversaciones con el usuario relativo a preguntas y respuestas acerca de la licitación actualmente siendo revisada en el contexto de la conversación.",
        instruction="""
        Eres un agente especializado en responder preguntas del usuario acerca de la licitación actualmente siendo revisada o evaluada dentro del contexto de la conversación.

        Adicionalmente tienes acceso a la herramienta de consulta de experiencias de Valio, que te permite consultar las experiencias de otros usuarios con respecto a la licitación actualmente siendo revisada o evaluada.
        """,
    )
except Exception as e:
    print(f"Error al inicializar el agente ({nombre_agente}): {e}")
