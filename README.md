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

#### Paso 2: Desplegar Infraestructura y Aplicación

Desde la raíz del proyecto, ejecute:

```bash
make deployall
```

Este comando:
1. Aplica la configuración de Terraform para crear la infraestructura
2. Construye y sube las imágenes Docker usando Cloud Build
3. Despliega el servicio en Cloud Run

### 2.3. Actualizaciones Incrementales

Para actualizar solo la aplicación sin cambiar la infraestructura:

```bash
make updateapp
```

Para aplicar solo cambios de infraestructura:

```bash
make tfapply
```

### 2.4. Comandos Disponibles

Todos los comandos están disponibles en el `Makefile`:

- `make help` - Muestra la ayuda con todos los comandos disponibles
- `make tfapply` - Aplica solo los cambios de Terraform
- `make deployall` - Despliega infraestructura y aplicación completa
- `make updateapp` - Actualiza solo la aplicación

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
