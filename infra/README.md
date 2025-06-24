# Infraestructura para despliegue en Google Cloud

Este módulo contiene la configuración de Terraform para desplegar la aplicación Dockerizada en una instancia de Google Compute Engine (VPS), la cual ejecutará el contenedor mediante Docker.

## Estado remoto
El estado de Terraform se almacena en el bucket: `dev_asistente_licitaciones_tf_state`.

## Archivos principales
- `main.tf`: Recursos principales de GCP y lógica de despliegue.
- `variables.tf`: Variables requeridas para personalizar el despliegue.
- `startup.sh`: Script de inicio que instala Docker y deja comandos de ejemplo para clonar, construir y ejecutar el contenedor.

## Pasos generales
1. Crea el bucket de estado si no existe: `dev_asistente_licitaciones_tf_state`.
2. Personaliza las variables necesarias en un archivo `terraform.tfvars` o expórtalas como variables de entorno.
3. **Ejecuta Terraform primero para crear el repositorio de Artifact Registry:**
   ```bash
   terraform init
   terraform apply
   ```
   Esto creará el repositorio `asistente-licitaciones-repo` en tu proyecto y región.
4. **Luego construye y sube la imagen Docker a Artifact Registry usando Cloud Build:**
   ```bash
   gcloud builds submit \
     --project=tu-project-id \
     --tag REGION-docker.pkg.dev/tu-project-id/asistente-licitaciones-repo/asistente-licitaciones-app:latest .
   ```
   - Reemplaza `tu-project-id` por el ID de tu proyecto de Google Cloud (ejemplo: `mi-proyecto-12345`).
   - Reemplaza `REGION` por la región configurada (ejemplo: `us-west1`).
   - Debes tener permisos de Cloud Build y Artifact Registry, y la API `cloudbuild.googleapis.com` habilitada.

5. Si necesitas actualizar la imagen, repite solo el paso 4.

## Notas
- Ya no es necesario el script `startup.sh`.
- Asegúrate de que la service account tenga permisos suficientes sobre Artifact Registry y Cloud Run.
- Si recibes errores de permisos, revisa que estés autenticado con una cuenta que tenga los roles adecuados y el proyecto correcto.
- Para producción, protege el acceso a las credenciales y nunca subas secretos a repositorios públicos.
