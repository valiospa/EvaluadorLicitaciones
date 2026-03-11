# Infraestructura para despliegue en Google Cloud

Este módulo contiene la configuración de Terraform para desplegar la aplicación como un servicio multi-contenedor en Google Cloud Run.

## Estado remoto
El estado de Terraform se almacena en el bucket: `dev_asistente_licitaciones_tf_state`.

## Arquitectura
La aplicación se despliega como un servicio de Cloud Run con tres contenedores:
- **app**: Contenedor principal de la aplicación Python
- **oauth2-proxy**: Gestiona autenticación y autorización
- **nginx**: Reverse proxy y punto de entrada

## Archivos principales
- `main.tf`: Recursos principales de GCP y lógica de despliegue
- `variables.tf`: Variables requeridas para personalizar el despliegue
- `outputs.tf`: Salidas útiles del despliegue

## Prerrequisitos
1. Tener configurado el proyecto de GCP: `gcloud config set project gen-lang-client-0911044727`
2. Tener habilitadas las APIs necesarias:
   - Vertex AI API
   - `spreadsheets.googleapis.com`
   - `drive.googleapis.com`
   - `cloudbuild.googleapis.com`
   - `run.googleapis.com`
   - `artifactregistry.googleapis.com`

## Despliegue

### Desde la raíz del proyecto:
```bash
# Desplegar infraestructura y aplicación
make deployall

# Solo aplicar cambios de infraestructura
make tfapply
```

### Desde el directorio infra:
```bash
# Inicializar Terraform (solo primera vez)
terraform init

# Aplicar configuración
terraform apply -auto-approve
```

## Actualización de imágenes
Las imágenes Docker se construyen automáticamente mediante Cloud Build cuando se ejecuta:
- `make updateapp` desde la raíz del proyecto
- `gcloud builds submit --config cloudbuild.[app|nginx|oauth2-proxy].yaml` para construcción individual

## Variables de configuración
Las variables se pueden definir en `terraform.tfvars` o como variables de entorno:
- `project_id`: ID del proyecto de GCP
- `region`: Región de GCP (por defecto: us-west1)
- `vertexai_agent_engine_resource_id`: ID del agent engine
- `gs_artifact_bucket_name`: Nombre del bucket para artefactos

## Notas de seguridad
- Asegúrate de que la service account tenga permisos suficientes
- Las credenciales se gestionan mediante service account keys montadas como secretos
- Para producción, considera usar Secret Manager en lugar de archivos de credenciales
