# Asistente de Licitaciones

Este documento describe la arquitectura y los procesos de desarrollo y despliegue para la aplicación "Asistente de Licitaciones".

## 1. Arquitectura de Despliegue en Cloud Run

La aplicación se despliega en Google Cloud Run como un servicio multi-contenedor gestionado por Terraform. Esta arquitectura consta de tres componentes principales:

1. **`app`**: El contenedor principal de la aplicación backend (Python/FastAPI).
2. **`oauth2-proxy`**: Gestiona la autenticación y autorización a través de Google OAuth2, protegiendo los endpoints sensibles.
3. **`nginx`**: Actúa como un reverse proxy. Es el único punto de entrada público y dirige el tráfico a la `app` o al `oauth2-proxy` según la ruta solicitada.

La infraestructura como código (IaC) se encuentra en el directorio `infra/` y utiliza Terraform para provisionar todos los recursos de GCP.

---

## 2. Despliegue en Producción (Google Cloud Run)

Siga estos pasos para un despliegue completo desde cero o para realizar actualizaciones.

### 2.1. Prerrequisitos

- [Google Cloud SDK](https://cloud.google.com/sdk/docs/install) (`gcloud`) instalado y autenticado.
- [Terraform](https://developer.hashicorp.com/terraform/tutorials/aws-get-started/install-cli) instalado.
- Permisos de IAM adecuados en su cuenta de GCP para gestionar Artifact Registry, Cloud Build y Cloud Run.

### 2.2. Despliegue Inicial (Desde Cero)

#### Paso 1: Configurar el Proyecto de GCP

Asegúrese de que `gcloud` esté apuntando al proyecto correcto:

```bash
gcloud config set project gen-lang-client-0911044727
```

#### Paso 2: Construir y Subir las Imágenes Docker

Es **CRUCIAL** construir las imágenes a través de Cloud Build para evitar errores de arquitectura de CPU (`exec format error`), especialmente si se desarrolla en una máquina con chip ARM (como un Mac M1/M2/M3).

Ejecute los siguientes comandos desde la raíz del proyecto para construir cada imagen:

```bash
# 1. Construir la imagen de la aplicación principal
gcloud builds submit --project=gen-lang-client-0911044727 --config cloudbuild.app.yaml .

# 2. Construir la imagen de oauth2-proxy (garantiza la arquitectura AMD64 correcta)
gcloud builds submit --project=gen-lang-client-0911044727 --config cloudbuild.oauth2-proxy.yaml .

# 3. Construir la imagen de Nginx
gcloud builds submit --project=gen-lang-client-0911044727 --config cloudbuild.nginx.yaml .
```

#### Paso 3: Desplegar la Infraestructura con Terraform

Una vez que las imágenes están en Artifact Registry, despliegue el servicio:

1. Navegue al directorio de infraestructura:

   ```bash
   cd infra
   ```

2. Inicialice Terraform (solo la primera vez):

   ```bash
   terraform init
   ```

3. Aplique la configuración para crear los recursos:

   ```bash
   terraform apply -auto-approve
   ```

Terraform provisionará el servicio de Cloud Run y mostrará la URL final en la salida.

### 2.3. Mantenimiento y Actualizaciones Incrementales

- **Si modifica el código de la aplicación (`app`):**
  1. Reconstruya y suba únicamente la imagen de la `app` con `gcloud builds submit --config cloudbuild.app.yaml .`
  2. Vuelva a ejecutar `terraform apply -auto-approve` en el directorio `infra`.

- **Si modifica la configuración de Nginx (`nginx.conf`):**
  1. Reconstruya y suba únicamente la imagen de `nginx` con `gcloud builds submit --config cloudbuild.nginx.yaml .`
  2. Vuelva a ejecutar `terraform apply -auto-approve`.

- **Si modifica la infraestructura de Terraform (`infra/*.tf`):**
  1. Simplemente ejecute `terraform apply -auto-approve`.

### 2.4. Destruir el Entorno

Para eliminar todos los recursos creados por Terraform y evitar costes:

```bash
cd infra
terraform destroy -auto-approve
```

> **Nota**: Esto no eliminará las imágenes de Docker de Artifact Registry.

---

## 3. Desarrollo Local

Para desarrollo y pruebas locales, puede usar `uv` o `docker-compose`.

### 3.1. Usando `uv` (Recomendado para desarrollo rápido)

```bash
# Instalar dependencias
uv pip install -r requirements.txt

# Ejecutar con auto-reload
uv run watchmedo auto-restart --patterns="agent/*.py" --recursive -- adk web --session_service_uri=sqlite:///sessions_db.sqlite --artifact_service_uri=gs://<GS_ARTIFACT_BUCKET_NAME>
```

### 3.2. Usando `docker-compose`

El archivo `docker-compose.yml` simula el entorno de producción de Cloud Run.

1. **Construir las imágenes localmente:**

   ```bash
   docker-compose build
   ```

2. **Iniciar los servicios:**

   ```bash
   docker-compose up
   ```

La aplicación estará disponible en `<http://localhost:9000>`.
