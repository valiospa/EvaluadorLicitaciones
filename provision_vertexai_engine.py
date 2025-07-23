import vertexai

from google.adk.agents import Agent
from vertexai.preview.reasoning_engines import AdkApp
from vertexai import agent_engines
from agent.models import MODEL_GEMINI_2_5_FLASH

import json
import subprocess

def get_terraform_outputs():
    output = subprocess.check_output([
        "terraform", "output", "-json"
    ], cwd="infra")
    return json.loads(output)

outputs = get_terraform_outputs()
vertexai.init(
    project=outputs["vertexai_project"]["value"],
    location=outputs["vertexai_region"]["value"],
    staging_bucket=f'gs://{outputs["vertexai_staging_bucket"]["value"]}',
)

agent = Agent(
    model=MODEL_GEMINI_2_5_FLASH,
    name='vertexai_memory_session_service_agent',
    instruction='Tu eres un asistente muy eficiente',
)

app = AdkApp(agent=agent)

remote_agent = agent_engines.create(
    app,
    requirements=["google-cloud-aiplatform[agent_engines,adk]"],
)
