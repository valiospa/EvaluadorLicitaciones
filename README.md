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

- [Google Cloud SDK](https://cloud.google.com/sdk/docs/install) (`gcloud`) instalado y autenticado.
- [Terraform](https://developer.hashicorp.com/terraform/tutorials/aws-get-started/install-cli) instalado.
- Permisos de IAM adecuados en su cuenta de GCP para gestionar Artifact Registry, Cloud Build y Cloud Run.

### 2.2. Despliegue Inicial (Desde Cero)

#### Paso 1: Configurar el Proyecto de GCP

Asegúrese de que `gcloud` esté apuntando al proyecto correcto:

```bash
gcloud config set project <ID_PROJECTO_GOOGLE_CLOUD>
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
