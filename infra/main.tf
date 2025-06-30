terraform {
  required_version = ">= 1.4.0"
  backend "gcs" {
    bucket = "dev_asistente_licitaciones_tf_state"
    prefix = "terraform/state"
  }
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 5.0.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

resource "google_artifact_registry_repository" "docker_repo" {
  provider      = google
  location      = var.region
  repository_id = var.artifact_registry_repo_name
  description   = "Repositorio para imágenes Docker de Asistente Licitaciones"
  format        = "DOCKER"
}

# NOTA: La construcción y subida de la imagen Docker debe hacerse con Cloud Build o localmente usando gcloud. Terraform no construye imágenes directamente.
# Ejemplo de comando para construir y subir la imagen:
# gcloud builds submit --tag "${google_artifact_registry_repository.docker_repo.repository_url}/asistente-licitaciones-app:latest" .

resource "google_cloud_run_service" "app" {
  name     = "asistente-licitaciones-app"
  location = var.region

  template {
    spec {
      containers {
        image = "${var.region}-docker.pkg.dev/${var.project_id}/${var.artifact_registry_repo_name}/asistente-licitaciones-app:latest"
        env {
          name  = "GS_ARTIFACT_BUCKET_NAME"
          value = var.gs_artifact_bucket_name
        }
        env {
          name  = "GOOGLE_API_KEY"
          value = var.google_api_key
        }
        env {
          name  = "GOOGLE_APPLICATION_CREDENTIALS"
          value = "/secrets/gcloud_service_account_key.json"
        }
        env {
          name  = "OAUTH2_PROXY_CLIENT_ID"
          value = var.oauth2_proxy_client_id
        }
        env {
          name  = "OAUTH2_PROXY_CLIENT_SECRET"
          value = var.oauth2_proxy_client_secret
        }
        env {
          name  = "OAUTH2_PROXY_COOKIE_SECRET"
          value = var.oauth2_proxy_cookie_secret
        }
        env {
          name  = "OAUTH2_PROXY_REDIRECT_URL"
          value = var.oauth2_proxy_redirect_url
        }
        ports {
          container_port = 9000
        }
        resources {
          limits = {
            memory = "1Gi"
            cpu    = "1"
          }
        }
      }
      service_account_name = var.service_account_email
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }

  autogenerate_revision_name = true
}

resource "google_cloud_run_service_iam_member" "public_invoker" {
  location = google_cloud_run_service.app.location
  service  = google_cloud_run_service.app.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
