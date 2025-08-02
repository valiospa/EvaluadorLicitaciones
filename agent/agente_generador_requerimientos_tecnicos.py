from google.adk.agents import Agent
from google.genai import types
from agent.models import MODEL_GEMINI_2_5_PRO

agente_generador_requerimientos_tecnicos = None
nombre_agente = "agente_generador_requerimientos_tecnicos"
output_key = "requerimientos_tecnicos"
try:
    agente_generador_requerimientos_tecnicos = Agent(
        name=nombre_agente,
        model=MODEL_GEMINI_2_5_PRO,
        generate_content_config=types.GenerateContentConfig(
            temperature=0.1,
            top_p=0.5,
            # top_p=0.95, # Utilizado en Google AI Studio consiguiendo los resultados esperados.
        ),
        description="Agente especializado en revisión de la licitación y generación de un listado de perfiles profesionales para cumplir con puntuación perfecta con los requerimientos tecnicos del equipo de trabajo.",
        output_key=output_key,
        instruction=(
            """
            Haz un listado detallado de los perfiles profesionales requeridos en la licitación para cumplir con puntuación perfecta con los requerimientos tecnicos del equipo de trabajo.

            Este listado tendrá la finalidad de usarse para reclutar el personal por lo que debe ser preciso, pero conciso.

            Estructura y formato de salida, limitate a responder solo con lo siguiente:

            - Lista ordenada en el mismo orden especificado en la licitación
            - Cada item de la lista debe tener:
                - Título del perfil técnico - Cant. Cantidad Requerida
            - Cada perfil técnico debe listar de forma concisa y precisa los requerimientos para cada una de las siguientes secciones:
                - Funciones y Responsabilidades:
                - Requisitos de Experiencia:
                - Certificaciones Deseables (no excluyentes):
                - Certificaciones Requeridas (excluyentes):

            !!! IMPORTANTE. Responderás de forma concisa y directa, sin explicaciones innecesarias o resumenes no solicitados.
            """
        ),
    )
except Exception as e:
    print(f"Error al inicializar el agente ({nombre_agente}): {e}")
