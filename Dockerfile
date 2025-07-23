# syntax=docker/dockerfile:1

FROM python:3.12-slim

# System dependencies
RUN apt-get update \
    && apt-get install -y pandoc \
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

# Set environment variable for bucket name (can be overridden at runtime)
ENV GS_ARTIFACT_BUCKET_NAME="your-bucket-name"

# Expose port (the app runs on 8000)
EXPOSE 8000

# Prepare agent environment
COPY --chown=root:root agent /app/agent
# COPY agent/env.example /app/agent/env.template
COPY .gcloud_service_account_key.json /secrets/gcloud_service_account_key.json

RUN chmod +x /app/agent && \
    echo '#!/bin/bash' > /entrypoint.sh && \
    echo 'set -e' >> /entrypoint.sh && \
    echo 'cp /app/agent/env.example /app/agent/.env' >> /entrypoint.sh && \
    echo 'if [ -n "$GOOGLE_API_KEY" ]; then' >> /entrypoint.sh && \
    echo '  sed -i "s|^GOOGLE_API_KEY=.*|GOOGLE_API_KEY=$GOOGLE_API_KEY|" /app/agent/.env' >> /entrypoint.sh && \
    echo 'fi' >> /entrypoint.sh && \
    echo 'echo "[Entrypoint] Lanzando backend Python..."' >> /entrypoint.sh && \
    echo 'uv run adk web --host 0.0.0.0 --port 8000 \
    --session_service_uri="agentengine://$VERTEXAI_AGENT_ENGINE_RESOURCE_ID" \
    --memory_service_uri="agentengine://$VERTEXAI_AGENT_ENGINE_RESOURCE_ID"  \
    --artifact_service_uri="gs://$GS_ARTIFACT_BUCKET_NAME"' >> /entrypoint.sh && \
    chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
