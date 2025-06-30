# syntax=docker/dockerfile:1

# Stage 1: Get oauth2-proxy binary from official image
FROM quay.io/oauth2-proxy/oauth2-proxy:v7.6.0 as oauth2proxy

# Stage 2: Build your Python app image
FROM python:3.12-slim

# System dependencies
RUN apt-get update \
    && apt-get install -y pandoc \
    && rm -rf /var/lib/apt/lists/*

# Copy oauth2-proxy binary from stage 1
COPY --from=oauth2proxy /bin/oauth2-proxy /usr/local/bin/oauth2-proxy

# Install nginx
RUN apt-get update && apt-get install -y nginx && rm -rf /var/lib/apt/lists/*

# Copy nginx config
COPY nginx.conf /etc/nginx/nginx.conf.template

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

# Expose port (the app runs on 9000)
EXPOSE 9000

# Create entrypoint script to generate agent/.env at runtime
COPY agent/.env.example agent/.env.template
COPY --chown=root:root agent /app/agent
COPY .gcloud_service_account_key.json /secrets/gcloud_service_account_key.json
RUN chmod +x /app/agent && \
    echo '#!/bin/sh' > /entrypoint.sh && \
    echo 'set -e' >> /entrypoint.sh && \
    echo 'cp /app/agent/.env.template /app/agent/.env' >> /entrypoint.sh && \
    echo 'if [ -n "$GOOGLE_API_KEY" ]; then' >> /entrypoint.sh && \
    echo '  sed -i "s|^GOOGLE_API_KEY=.*|GOOGLE_API_KEY=$GOOGLE_API_KEY|" /app/agent/.env' >> /entrypoint.sh && \
    echo 'fi' >> /entrypoint.sh && \
    echo 'echo "[Entrypoint] Lanzando backend Python..."' >> /entrypoint.sh && \
    echo 'uv run adk web --host 0.0.0.0 --port 8000 --session_service_uri=sqlite:///sessions_db.sqlite --artifact_service_uri="gs://$GS_ARTIFACT_BUCKET_NAME" > /tmp/backend.log 2>&1 &' >> /entrypoint.sh && \
    echo 'BACKEND_PID=$!' >> /entrypoint.sh && \
    echo 'echo "[Entrypoint] Lanzando oauth2-proxy..."' >> /entrypoint.sh && \
    echo 'oauth2-proxy \' >> /entrypoint.sh && \
    echo '  --provider=google \' >> /entrypoint.sh && \
    echo '  --client-id=${OAUTH2_PROXY_CLIENT_ID:-REEMPLAZA_CLIENT_ID} \' >> /entrypoint.sh && \
    echo '  --client-secret=${OAUTH2_PROXY_CLIENT_SECRET:-REEMPLAZA_CLIENT_SECRET} \' >> /entrypoint.sh && \
    echo '  --cookie-secret=${OAUTH2_PROXY_COOKIE_SECRET:-12345678901234567890123456789012} \' >> /entrypoint.sh && \
    echo '  --redirect-url=${OAUTH2_PROXY_REDIRECT_URL:-http://localhost:9000/oauth2/callback} \' >> /entrypoint.sh && \
    echo '  --http-address=0.0.0.0:4180 \' >> /entrypoint.sh && \
    echo '  --upstream=static://200 \' >> /entrypoint.sh && \
    echo '  --email-domain=* > /tmp/oauth2-proxy.log 2>&1 &' >> /entrypoint.sh && \
    echo 'OAUTH2_PROXY_PID=$!' >> /entrypoint.sh && \
    echo 'echo "[Entrypoint] Esperando a que el backend esté disponible en 0.0.0.0:8000..."' >> /entrypoint.sh && \
    echo 'for i in $(seq 1 20); do' >> /entrypoint.sh && \
    echo '  if nc -z 127.0.0.1 8000; then' >> /entrypoint.sh && \
    echo '    echo "[Entrypoint] Backend disponible!"' >> /entrypoint.sh && \
    echo '    break' >> /entrypoint.sh && \
    echo '  fi' >> /entrypoint.sh && \
    echo '  sleep 1' >> /entrypoint.sh && \
    echo 'done' >> /entrypoint.sh && \
    echo 'if ! nc -z 127.0.0.1 8000; then' >> /entrypoint.sh && \
    echo '  echo "[Entrypoint] ERROR: Backend Python no arrancó a tiempo"' >> /entrypoint.sh && \
    echo '  cat /tmp/backend.log' >> /entrypoint.sh && \
    echo '  kill $OAUTH2_PROXY_PID || true' >> /entrypoint.sh && \
    echo '  exit 1' >> /entrypoint.sh && \
    echo 'fi' >> /entrypoint.sh && \
    echo 'echo "[Entrypoint] Lanzando NGINX..."' >> /entrypoint.sh && \
    echo 'envsubst "${PORT}" < /etc/nginx/nginx.conf.template > /etc/nginx/nginx.conf' >> /entrypoint.sh && \
    echo 'nginx -g "daemon off;" &' >> /entrypoint.sh && \
    echo 'NGINX_PID=$!' >> /entrypoint.sh && \
    echo 'trap "kill $BACKEND_PID $OAUTH2_PROXY_PID $NGINX_PID; exit 0" SIGTERM SIGINT' >> /entrypoint.sh && \
    echo 'wait $BACKEND_PID $OAUTH2_PROXY_PID $NGINX_PID' >> /entrypoint.sh && \
    chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
