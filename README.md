# Asistente de Licitaciones

Este documento describe la arquitectura y los procesos de desarrollo y despliegue para la aplicación "Asistente de Licitaciones".

## Prompts Utiles

Consultar [Prompts Utiles](prompts_utiles.md)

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

- [uv](https://docs.astral.sh/uv/) manejador de paquetes de Python.
- [Google Cloud SDK](https://cloud.google.com/sdk/docs/install) (`gcloud`) instalado y autenticado.
- [Terraform](https://developer.hashicorp.com/terraform/tutorials/aws-get-started/install-cli) instalado.
- Permisos de IAM adecuados en su cuenta de GCP para gestionar Artifact Registry, Cloud Build y Cloud Run.
- En Google Drive crear la carpeta Recursos y **guardar el Excel llamado "Resumen_Experiencias_Valio.xlsx"**.
- Guardar el *id* del documento en Drive. Se puede obtener abriendo el Excel y copiando de la url. Ejemplo: `https://docs.google.com/spreadsheets/d/1wGXEhJHsM9Trsuo38pMiXNdoie7fPaP8/edit?gid=914681880#gid=914681880`. El id es `1wGXEhJHsM9Trsuo38pMiXNdoie7fPaP8`

### 2.2. Despliegue Inicial (Desde Cero)

#### Paso 1: Configurar el Proyecto de GCP

Establecer zona (usar: us-west1-a)
```bash
gcloud config set compute/zone us-west1-a
```

Establecer región
```bash
gcloud config set compute/region us-west1
```

Crear nueva configuración
```bash
gcloud config configurations create aplicacion-licitaciones
```

Autenticación para Application aplicacion-licitaciones
```bash
gcloud auth login
```

Establecer cuota de proyecto a aplicacion-licitaciones
```bash
gcloud auth application-default set-quota-project aplicacion-licitaciones
```

#### Paso 2: Configurar el Proyecto de GCP

Asegúrese de que `gcloud` esté apuntando al proyecto correcto:

```bash
gcloud config set project <ID_PROJECTO_GOOGLE_CLOUD>
```

#### Paso 3: Configurar Google OAuth

Dirigirse a la configuración de un nuevo cliente OAuth
Google Auth Platform -> Descripción general -> Crear desarrollo de la marca

1. Información de la app
- Nombre de la aplicación: Asistente Licitaciones
- Correo electrónico de asistencia al usuario: contactovalio@gmail.com

2. Público
- Externo. **Seleccionar este**. En etapa de Pruebas.

3. Crear Cliente (OAuth)
- Tipo: Aplicación Web
- Nombre: Asistente Licitaciones
- URI: `http://localhost:9000`
- URIs de redireccionamiento autorizados: `http://localhost:9000/oauth2/callback`
- Crear
- **Guardar json**, contiene id de cliente, secreto de cliente

#### Paso 4: Desplegar Infraestructura y Aplicación

1. Crear bucket donde se guardará la configuración de Terraform
	- En Google Cloud ir a Cloud Storage -> Buckets
	- Crear bucket con nombre unico en la región `us-west1`. Clase `standard`.
	- No debe ser publico. Aceptar sugerencia de impedimento de acceso publico.

2. _En la raiz del repositorio_ ejecutar lo siguiente respetando el orden:

```bash
# 1
make updateoauth2-proxy # Es esperable que falle en la etapa de despliegue con...
X Deploying...
  - Creating Revision...
  . Routing traffic...
Deployment failed

# 2
make updatenginx # Es esperable que falle en la etapa de despliegue con...
X Deploying...
  - Creating Revision...
  . Routing traffic...
Deployment failed

# 3
make updateapp # Este debería resultar exitoso.
```

3. **Obtener url publica de la aplicación en Cloud Run -> Servicios. Copiar la URL**

4. Actualizar las variables del proyecto
	- Ir al archivo `infra/terraform.tfvars`
	- No cambiar el valor para `region`

5. Actualizar url publica y callback en configuración de OAuth.

	- En Google Cloud ir a Google OAuth Platform -> Clientes
	- Agregar URL y URL callback usando la url publica del servicio de Cloud Run.


**Una vez completado lo anterior**. Desde la raíz del proyecto, ejecute:

```bash
make deployall
```

Este comando:
1. Aplica la configuración de Terraform para crear la infraestructura
2. Construye y sube las imágenes Docker usando Cloud Build
3. Despliega el servicio en Cloud Run

**IMPORTANTE**: Debido a que esta configuración depende del id del VertexAI Agent Engine, incialmente la aplicación no funcionará, pero una vez se conoca la url del servidor y el id del VertexAI Agent Engine, se reemplaza en la configuración y debería comenzar a funcionar.

#### Paso 5: Crear Despliegue de VertexAI Agent Engine

_Desde la raiz del repositorio_. Ejecutar...

```bash
uv sync
source .venv/bin/activate
python3 provision_vertexai_engine.py
```

#### Paso 5: Actualizar url de aplicación en Despliegue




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

---

## 4. Evaluaciones de Subagentes con ADK (CLI)

Se añadieron nuevos objetivos al `Makefile` para ejecutar evaluaciones de agentes y subagentes mediante la CLI de ADK, tal como lo documenta ADK en “adk eval”. Estos comandos permiten automatizar evaluaciones desde la terminal o integrarlas en CI/CD.

### 4.1. Comandos disponibles

- `make eval`
  - Ejecuta evaluaciones ADK vía CLI usando `uv run adk eval`.
  - Parámetros:
    - `AGENT`: nombre del agente o subagente.
      - Si se omite o es `agent`/`root`/`orchestrator`, se usa el agente orquestador del paquete `agent/`.
    - `EVALSET`: ruta(s) a archivo(s) `.evalset.json`.
      - Soporta especificar múltiples archivos separados por espacio.
      - Permite filtrar evaluaciones por nombre con el sufijo `:eval_1,eval_2`.
    - `CONFIG` (opcional): ruta a archivo de configuración para la evaluación.
    - `DETAIL=1` (opcional): imprime resultados detallados.
    - `SYMBOL` (opcional): nombre del símbolo Python a importar como `root_agent` cuando no coincide con el nombre del módulo.
- `make eval-list`
  - Lista los subagentes disponibles detectados en `agent/agente_*.py`.
- `make eval-clean`
  - Elimina los módulos wrapper generados en `.adk_eval_wrappers/`.

### 4.2. Cómo funciona

ADK espera que el módulo de agente provea un paquete llamado `agent` que exponga un `root_agent`. Para el orquestador ya existe `agent/agent.py` y `agent/__init__.py` que cumplen con este contrato.

Para subagentes (por ejemplo `agent/agente_evaluador_cvs.py` que exporta `agente_evaluador_cvs`), el target `eval` crea dinámicamente un wrapper en `.adk_eval_wrappers/<AGENT>/` con:

```python
# .adk_eval_wrappers/<AGENT>/__init__.py
from . import agent

# .adk_eval_wrappers/<AGENT>/agent.py
from agent.<AGENT> import <SYMBOL> as root_agent
```

De esta manera, `adk eval` puede ejecutarse contra cualquier subagente exponiéndolo como `root_agent`.

### 4.3. Ejemplos de uso

1. Ejecutar el orquestador con un solo evalset, mostrando detalle:

```bash
make eval AGENT=agent EVALSET=tests/evals/orquestador.evalset.json DETAIL=1
```

1. Ejecutar un subagente específico con un evalset:

```bash
make eval AGENT=agente_evaluador_cvs EVALSET=tests/evals/cvs.evalset.json
```

1. Ejecutar múltiples evalsets y filtrar casos por nombre:

```bash
make eval \
  AGENT=agente_generador_cvs \
  EVALSET="tests/evals/set_a.evalset.json tests/evals/set_b.evalset.json:eval_a,eval_b" \
  DETAIL=1
```

1. Especificar un símbolo alternativo cuando el nombre exportado no coincide con el del módulo:

```bash
# Si el archivo agent/mi_subagente.py exporta una variable llamada "mi_agente"
make eval AGENT=mi_subagente SYMBOL=mi_agente EVALSET=tests/evals/mi_evalset.evalset.json
```

1. Utilizar un archivo de configuración de evaluación:

```bash
make eval AGENT=agente_evaluador_oferta EVALSET=tests/evals/oferta.evalset.json CONFIG=tests/evals/config.json
```

1. Utilidades:

```bash
# Listar subagentes detectados
make eval-list

# Limpiar wrappers generados
make eval-clean
```

### 4.4. Requisitos

- `uv` y `google-adk` están declarados en `pyproject.toml` y se instalan con:

```bash
uv sync --group dev
```

> Nota: Los artefactos y sesiones dependen de cómo ejecute ADK; ajuste parámetros adicionales de `adk eval` según sus necesidades.

### 4.5. Evalset de ejemplo

Para comenzar rápidamente, puedes crear un evalset mínimo en `tests/evals/ejemplo.evalset.json`:

```json
{
  "eval_set_id": "ejemplo_minimo",
  "name": "Evalset de ejemplo mínimo",
  "description": "Evalset de ejemplo con una sesión mínima.",
  "eval_cases": [
    {
      "eval_id": "session_01",
      "conversation": [
        {
          "user_content": {
            "parts": [{ "text": "Hola, ¿qué puedes hacer?" }],
            "role": "user"
          },
          "final_response": {
            "parts": [{ "text": "" }],
            "role": null
          },
          "intermediate_data": {
            "tool_uses": [],
            "intermediate_responses": []
          }
        }
      ],
      "session_input": {
        "app_name": "asistente_licitaciones",
        "user_id": "user",
        "state": {}
      }
    }
  ]
}
```

Luego ejecuta, por ejemplo, contra el subagente `agente_generador_cvs`:

```bash
make eval AGENT=agente_generador_cvs EVALSET=tests/evals/ejemplo.evalset.json DETAIL=1
```
