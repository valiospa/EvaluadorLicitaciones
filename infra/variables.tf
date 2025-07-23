variable "project_id" {
  description = "ID del proyecto de Google Cloud"
  type        = string
}

variable "region" {
  description = "Región de Google Cloud para los recursos principales"
  type        = string
  default     = "us-west1"
}

variable "zone" {
  description = "Zona de Google Cloud para la VM"
  type        = string
  default     = "us-west1-a"
}

variable "machine_type" {
  description = "Tipo de máquina para la instancia de Compute Engine"
  type        = string
  default     = "e2-medium"
}

variable "service_account_email" {
  description = "Email de la service account con permisos adecuados"
  type        = string
}

variable "artifact_registry_repo_name" {
  description = "Nombre del repositorio de Artifact Registry para las imágenes Docker"
  type        = string
  default     = "asistente-licitaciones-repo"
}

variable "gs_artifact_bucket_name" {
  description = "Nombre del bucket de Google Cloud Storage para artifacts"
  type        = string
}

variable "vertexai_agent_engine_resource_id" {
  description = "ID del recurso de Vertex AI Engine Agent"
  type        = string
}

variable "google_api_key" {
  description = "API Key de Google Gemini"
  type        = string
}

variable "oauth2_proxy_client_id" {
  description = "OAuth2 Proxy Google Client ID"
  type        = string
  default     = ""
}

variable "oauth2_proxy_client_secret" {
  description = "OAuth2 Proxy Google Client Secret"
  type        = string
  default     = ""
}

variable "oauth2_proxy_cookie_secret" {
  description = "OAuth2 Proxy Cookie Secret (32 bytes)"
  type        = string
  default     = ""
}

variable "oauth2_proxy_redirect_url" {
  description = "OAuth2 Proxy Redirect URL"
  type        = string
  default     = "http://localhost:9000/oauth2/callback"
}

variable "oauth2_proxy_email_domains" {
  description = "Dominios de correo electrónico autorizados por OAuth2 Proxy (separados por coma o '*' para todos)"
  type        = string
  default     = "*"
}

variable "nginx_image_name" {
  description = "Nombre de la imagen Docker para Nginx en Artifact Registry"
  type        = string
  default     = "asistente-licitaciones-nginx"
}

variable "oauth2_proxy_image_name" {
  description = "Nombre de la imagen Docker para OAuth2 Proxy en Artifact Registry"
  type        = string
  default     = "asistente-licitaciones-oauth2-proxy"
}

variable "public_host" {
  description = "Host público de Cloud Run para redirecciones correctas"
  type        = string
}
