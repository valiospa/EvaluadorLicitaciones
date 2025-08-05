# syntax=docker/dockerfile:1

FROM python:3.12-slim

# System dependencies
RUN apt-get update \
    && apt-get install -y pandoc git \
    && rm -rf /var/lib/apt/lists/*

# Install uv (modern Python package/dependency manager)
RUN pip install --no-cache-dir uv

# Set workdir
WORKDIR /app

# Copy dependency files first for better cache usage
COPY pyproject.toml ./
COPY uv.lock ./

# Install dependencies using uv
RUN uv pip install --system --no-deps .

# Copy the rest of the application code
COPY . .

# Expose port (the app runs on 8000)
EXPOSE 8000

COPY .gcloud_service_account_key.json /secrets/gcloud_service_account_key.json

CMD uv run adk web \
    --host 0.0.0.0 \
    --port 8000 \
    --session_service_uri=agentengine://$VERTEXAI_AGENT_ENGINE_RESOURCE_ID \
    --memory_service_uri=agentengine://$VERTEXAI_AGENT_ENGINE_RESOURCE_ID \
    --artifact_service_uri=gs://$GS_ARTIFACT_BUCKET_NAME
