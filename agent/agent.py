from google.adk.runners import Runner
from google.adk.agents import Agent, SequentialAgent
from google.adk.sessions import DatabaseSessionService
from google.adk.artifacts import InMemoryArtifactService
from agent.agente_analizador_licitaciones import agente_analizador_licitaciones
from agent.agente_generador_formularios import agente_generador_formularios

db_url = "sqlite:///./sessions_db.sqlite"
# Configure the artifact service to handle DOCX file storage
artifact_service = InMemoryArtifactService()
session_service = DatabaseSessionService(db_url)

root_agent = SequentialAgent(
    sub_agents=[
        agente_analizador_licitaciones,
        agente_generador_formularios,
    ],
    name="root_agent",
    description="Agente principal que coordina el análisis de licitaciones y la generación de formularios",
)

root_runner = None
try:
    root_runner = Runner(
        agent=root_agent,
        app_name="asistente_de_licitaciones",
        artifact_service=artifact_service,
        session_service=session_service,
    )
except Exception as e:
    print(f"Error al inicializar el agente: {e}")
