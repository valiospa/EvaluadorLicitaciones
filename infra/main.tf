terraform {
  required_version = ">= 1.4.0"
  backend "gcs" {
    bucket = "prod_asistente_licitaciones_tf_state"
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

# 1. Repositorio de Artifact Registry (existente)
resource "google_artifact_registry_repository" "docker_repo" {
  provider      = google
  location      = var.region
  repository_id = var.artifact_registry_repo_name
  description   = "Repositorio para imágenes Docker de Asistente Licitaciones"
  format        = "DOCKER"
}

resource "google_storage_bucket" "vertexai_staging_bucket" {
  project  = var.project_id
  name     = "${var.project_id}-vertexai-staging"
  location = var.region
}

# Servicio de Cloud Run con 3 contenedores
resource "google_cloud_run_v2_service" "app" {
  name                = "asistente-licitaciones-app"
  location            = var.region
  deletion_protection = false

  template {
    service_account = var.service_account_email
    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    containers {
      # Contenedor Nginx (Ingress)
      name  = "nginx"
      image = "${var.region}-docker.pkg.dev/${var.project_id}/${var.artifact_registry_repo_name}/${var.nginx_image_name}:latest"
      ports {
        container_port = 9000
      }
      env {
        name  = "APP_HOST"
        value = "localhost"
      }
      env {
        name  = "OAUTH2_PROXY_HOST"
        value = "localhost"
      }
      env {
        name  = "PUBLIC_HOST"
        value = var.public_host
      }
      env {
        name  = "PUBLIC_SCHEME"
        value = "https"
      }
      resources {
        limits = {
          cpu    = "1000m"
          memory = "512Mi"
        }
      }
      startup_probe {
        initial_delay_seconds = 30
        timeout_seconds       = 5
        period_seconds        = 10
        failure_threshold     = 10
        http_get {
          path = "/health"
          port = 9000
        }
      }
      depends_on = ["app", "oauth2-proxy"]
    }

    containers {
      # Contenedor de la aplicación principal
      name  = "app"
      image = "${var.region}-docker.pkg.dev/${var.project_id}/${var.artifact_registry_repo_name}/asistente-licitaciones-app:latest"
      env {
        name  = "GS_ARTIFACT_BUCKET_NAME"
        value = var.gs_artifact_bucket_name
      }
      # env {
      #   name  = "GOOGLE_API_KEY"
      #   value = var.google_api_key
      # }
      env {
        name  = "GOOGLE_GENAI_USE_VERTEXAI"
        value = "TRUE"
      }
      env {
        name  = "GOOGLE_APPLICATION_CREDENTIALS"
        value = "/secrets/gcloud_service_account_key.json"
      }
      env {
        name  = "PORT"
        value = "8000"
      }
      env {
        name  = "VERTEXAI_AGENT_ENGINE_RESOURCE_ID"
        value = var.vertexai_agent_engine_resource_id
      }
      env {
        name  = "GOOGLE_CLOUD_AGENT_ENGINE_ID"
        value = var.vertexai_agent_engine_resource_id
      }
      env {
        name  = "GOOGLE_CLOUD_PROJECT"
        value = var.project_id
      }
      env {
        name  = "GOOGLE_CLOUD_LOCATION"
        value = var.region
      }
      env {
        name  = "EXPERIENCIA_VALIO_SPREADSHEET_ID"
        value = var.experiencia_valio_spreadsheet_id
      }
      resources {
        limits = {
          cpu    = "2000m"
          memory = "2Gi"
        }
      }
      startup_probe {
        initial_delay_seconds = 20
        timeout_seconds       = 5
        period_seconds        = 10
        failure_threshold     = 10
        http_get {
          path = "/dev-ui"
          port = 8000
        }
      }
    }

    containers {
      # Contenedor OAuth2 Proxy
      name  = "oauth2-proxy"
      image = "${var.region}-docker.pkg.dev/${var.project_id}/${var.artifact_registry_repo_name}/${var.oauth2_proxy_image_name}:latest"
      startup_probe {
        initial_delay_seconds = 10
        timeout_seconds       = 5
        period_seconds        = 10
        failure_threshold     = 3
        http_get {
          path = "/ping"
          port = 4180
        }
      }
      args = [
        "--http-address=0.0.0.0:4180",
        "--provider=google",
        "--email-domain=${var.oauth2_proxy_email_domains}",
        "--upstream=http://localhost:8000", # Placeholder, nginx maneja el upstream real
        "--client-id=${var.oauth2_proxy_client_id}",
        "--client-secret=${var.oauth2_proxy_client_secret}",
        "--cookie-secret=${var.oauth2_proxy_cookie_secret}",
        "--redirect-url=${var.oauth2_proxy_redirect_url}",
      ]

      resources {
        limits = {
          cpu    = "1000m"
          memory = "512Mi"
        }
      }
    }
  }

  traffic {
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
    percent = 100
  }
}

# IAM para permitir acceso público al servicio de Cloud Run
resource "google_cloud_run_v2_service_iam_member" "public_invoker" {
  location = google_cloud_run_v2_service.app.location
  name     = google_cloud_run_v2_service.app.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
