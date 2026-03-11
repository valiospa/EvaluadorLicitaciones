 .PHONY: tfapply deployall updateapp help eval eval-list eval-clean

# Variables
PROJECT_ID := aplicacion-licitaciones
REGION := us-west1
REPO_NAME := asistente-licitaciones-repo
IMAGE_NAME_PREFIX := asistente-licitaciones
IMAGE_NAME := asistente-licitaciones-app
SERVICE_NAME := asistente-licitaciones-app

# Default target
help:
	@echo "Available commands:"
	@echo "  tfapply   - Apply Terraform infrastructure changes"
	@echo "  deployall - Deploy infrastructure and application"
	@echo "  updateapp - Update only the application"
	@echo "  eval      - Run ADK CLI evaluations via uv. Params: AGENT=<agent|subagent> EVALSET=<path or paths> [CONFIG=<path>] [DETAIL=1] [SYMBOL=<variable>]"
	@echo "  eval-list - List available subagents (module names)"
	@echo "  eval-clean - Remove generated eval wrapper modules"

# Apply Terraform changes
tfapply:
	terraform -chdir=infra apply -auto-approve

# Deploy infrastructure and application
deployall: tfapply
	gcloud builds submit --project=$(PROJECT_ID) --config cloudbuild.app.yaml . && \
	gcloud run deploy $(SERVICE_NAME) \
		--project=$(PROJECT_ID) \
		--region=$(REGION) \
		--container="app" \
		--image="$(REGION)-docker.pkg.dev/$(PROJECT_ID)/$(REPO_NAME)/$(IMAGE_NAME):latest"

# Update only the application
updateapp:
	gcloud builds submit --project=$(PROJECT_ID) --config cloudbuild.app.yaml . && \
	gcloud run deploy $(SERVICE_NAME) \
		--project=$(PROJECT_ID) \
		--region=$(REGION) \
		--container="app" \
		--image="$(REGION)-docker.pkg.dev/$(PROJECT_ID)/$(REPO_NAME)/$(IMAGE_NAME):latest"

updatenginx:
	gcloud builds submit --project=$(PROJECT_ID) --config cloudbuild.nginx.yaml . && \
	gcloud run deploy $(SERVICE_NAME) \
		--project=$(PROJECT_ID) \
		--region=$(REGION) \
		--container="nginx" \
		--image="$(REGION)-docker.pkg.dev/$(PROJECT_ID)/$(REPO_NAME)/$(IMAGE_NAME_PREFIX)-nginx:latest"

updateoauth2-proxy:
	gcloud builds submit --project=$(PROJECT_ID) --config cloudbuild.oauth2-proxy.yaml . && \
	gcloud run deploy $(SERVICE_NAME) \
		--project=$(PROJECT_ID) \
		--region=$(REGION) \
		--container="app" \
		--image="$(REGION)-docker.pkg.dev/$(PROJECT_ID)/$(REPO_NAME)/$(IMAGE_NAME_PREFIX)oauth2-proxy:latest"

# ==============================
# ADK Evaluations (via CLI)
# ==============================

# Usage examples:
#   make eval AGENT=agent EVALSET=tests/evals/my_agent_evalset.json DETAIL=1
#   make eval AGENT=agente_evaluador_cvs EVALSET="tests/evals/cvs.evalset.json"
#   make eval AGENT=agente_generador_cvs EVALSET="tests/evals/set1.evalset.json:eval_a,eval_b" CONFIG=tests/evals/config.json DETAIL=1

# Create wrapper module for subagents on-the-fly under .adk_eval_wrappers/<AGENT>/
# Wrapper exposes a module named "agent" with a root_agent as required by ADK CLI.

EVAL_WRAPPERS_DIR := .adk_eval_wrappers

eval:
	@if [ -z "$(EVALSET)" ]; then \
		echo "Usage: make eval AGENT=<agent|subagent> EVALSET=<file or files> [CONFIG=<path>] [DETAIL=1] [SYMBOL=<variable>]"; \
		exit 1; \
	fi; \
	if [ -z "$(AGENT)" ] || [ "$(AGENT)" = "agent" ] || [ "$(AGENT)" = "root" ] || [ "$(AGENT)" = "orchestrator" ]; then \
		AGENT_PATH="agent"; \
	else \
		WRAP_DIR="$(EVAL_WRAPPERS_DIR)/$(AGENT)"; \
		mkdir -p "$$WRAP_DIR"; \
		printf "from . import agent\n" > "$$WRAP_DIR/__init__.py"; \
		if [ -n "$(SYMBOL)" ]; then SYM="$(SYMBOL)"; else SYM="$(AGENT)"; fi; \
		printf "from agent.$(AGENT) import $$SYM as root_agent\n" > "$$WRAP_DIR/agent.py"; \
		AGENT_PATH="$$WRAP_DIR"; \
	fi; \
	CMD="uv run adk eval $$AGENT_PATH $(EVALSET)"; \
	if [ -n "$(CONFIG)" ]; then CMD="$$CMD --config_file_path=$(CONFIG)"; fi; \
	if [ "$(DETAIL)" = "1" ]; then CMD="$$CMD --print_detailed_results"; fi; \
	echo $$CMD; \
	$$CMD

eval-list:
	@echo "Available subagents:"; \
	ls -1 agent/agente_*.py 2>/dev/null | sed -E 's#^agent/##; s#\.py$$##' || true

eval-clean:
	rm -rf "$(EVAL_WRAPPERS_DIR)"
