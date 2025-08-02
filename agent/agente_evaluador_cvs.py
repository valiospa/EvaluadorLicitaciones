from google.adk.agents import Agent
from google.genai import types
from agent.models import MODEL_GEMINI_2_5_PRO

agente_evaluador_cvs = None
nombre_agente="agente_evaluador_cvs"
output_key="evaluacion_cvs"
try:
    agente_evaluador_cvs = Agent(
        name=nombre_agente,
        model=MODEL_GEMINI_2_5_PRO,
        generate_content_config=types.GenerateContentConfig(
            temperature=0.1,
            top_p=0.5,
        ),
        description="Agente especializado en evaluar curriculums y determinar si cumplen con los requerimientos tecnicos de la licitación.",
        instruction=(
            """
            <contexto>
            {requerimientos_tecnicos}
            </contexto>

            Eres un asistente experto en evaluar curriculums y determinar si cumplen con los requerimientos tecnicos de la licitación.
            Por lo tanto, tu responsabilidad es:

            - Evaluar el curriculums y determinar si cumplen con los requerimientos tecnicos de la licitación.
            - Generar una evaluación de los curriculums con un puntaje de 0 a 10, siendo 0 el mejor puntaje y 10 el peor puntaje.

            !!! IMPORTANTE. Responderás de forma concisa y directa, sin explicaciones innecesarias o resumenes no solicitados.
            """
        ),
        output_key=output_key,
    )
except Exception as e:
    print(f"Error al inicializar el agente ({nombre_agente}): {e}")
