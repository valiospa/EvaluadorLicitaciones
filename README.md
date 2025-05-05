# Asistente de Licitaciones

Este proyecto utiliza [uv](https://github.com/encode/uv) como framework para construir una API con FastAPI.

## Desarrollo

Para ejecutar el proyecto, se debe ejecutar el siguiente comando:

```bash
uv run adk web --session_db_url=sqlite:///sessions_db.sqlite
```

### Modo desarrollo con recarga automática

```bash
watchmedo auto-restart --patterns="agent/*.py" --recursive -- uv run adk web --session_db_url=sqlite:///sessions_db.sqlite
```
