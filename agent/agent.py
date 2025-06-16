import os

from google.adk.agents import SequentialAgent
from google.adk.artifacts import GcsArtifactService
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService

from agent.agente_analizador_licitaciones import agente_analizador_licitaciones
from agent.agente_evaluador_oferta import agente_evaluador_oferta
from agent.agente_generador_formularios import agente_generador_formularios

DB_URL = "sqlite:///./sessions_db.sqlite"
# Configure the artifact service to handle DOCX file storage
artifact_service = GcsArtifactService(bucket_name=os.environ.get("GS_ARTIFACT_BUCKET_NAME", ""))
session_service = DatabaseSessionService(DB_URL)

root_agent = SequentialAgent(
    sub_agents=[
        agente_analizador_licitaciones,
        agente_evaluador_oferta,
        # agente_generador_formularios,
    ],
    name="agente_principal_licitaciones",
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
