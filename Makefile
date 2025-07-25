.PHONY: tfapply deployall updateapp help

# Variables
PROJECT_ID := gen-lang-client-0911044727
REGION := us-west1
REPO_NAME := asistente-licitaciones-repo
IMAGE_NAME := asistente-licitaciones-app
SERVICE_NAME := asistente-licitaciones-app

# Default target
help:
	@echo "Available commands:"
	@echo "  tfapply   - Apply Terraform infrastructure changes"
	@echo "  deployall - Deploy infrastructure and application"
	@echo "  updateapp - Update only the application"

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
