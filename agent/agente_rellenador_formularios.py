from google.adk.agents import Agent
from google.genai import types

from agent.models import MODEL_GEMINI_2_5_PRO

agente_rellenador_formularios = None
nombre_agente = "agente_rellenador_formularios"
output_key = "formularios_rellenados"
try:
    agente_rellenador_formularios = Agent(
        name=nombre_agente,
        model=MODEL_GEMINI_2_5_PRO,
        generate_content_config=types.GenerateContentConfig(
            temperature=0.1,
            top_p=0.5,
        ),
        output_key=output_key,
        description="Agente especializaddo en rellenar formularios de licitacion con la informacion del oferente",
        instruction="TBD",
    )
except Exception as e:
    print(f"Error al inicializar el agente ({nombre_agente}): {e}")
