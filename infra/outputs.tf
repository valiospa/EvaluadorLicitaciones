output "vertexai_project" {
  value = var.project_id
}

output "vertexai_region" {
  value = var.region
}

output "vertexai_staging_bucket" {
  value = google_storage_bucket.vertexai_staging_bucket.name
}
