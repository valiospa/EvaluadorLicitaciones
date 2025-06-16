# Asistente de Licitaciones

Este proyecto utiliza [uv](https://github.com/encode/uv) como framework para construir una API con FastAPI.

## Desarrollo

Para ejecutar el proyecto, se debe ejecutar el siguiente comando:

```bash
uv run watchmedo auto-restart --patterns="agent/*.py" --recursive -- adk web --session_service_uri=sqlite:///sessions_db.sqlite --artifact_service_uri=gs://<GS_ARTIFACT_BUCKET_NAME>
```

