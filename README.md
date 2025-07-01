# Asistente de Licitaciones

Este proyecto utiliza [uv](https://github.com/encode/uv) como framework para construir una API con FastAPI.

## Desarrollo

Para ejecutar el proyecto localmente, se debe ejecutar el siguiente comando:

```bash
uv run watchmedo auto-restart --patterns="agent/*.py" --recursive -- adk web --session_service_uri=sqlite:///sessions_db.sqlite --artifact_service_uri=gs://<GS_ARTIFACT_BUCKET_NAME>
```

## Uso con Docker

Esta aplicación puede ser contenerizada y ejecutada fácilmente usando Docker. A continuación se detallan los pasos:

---

## Despliegue sin autenticación (modo "no_auth_agent")

Si tienes problemas con la autenticación (por ejemplo, con oauth2-proxy o Google), puedes desplegar la aplicación sin ninguna capa de autenticación utilizando el archivo `Dockerfile.no_auth_agent` incluido en el proyecto.

Para ello, simplemente construye y ejecuta la imagen usando ese Dockerfile:

```bash
docker build -f Dockerfile.no_auth_agent -t asistente-licitaciones-app:no-auth .
docker run --rm -p 9000:9000 -e GOOGLE_API_KEY=TU_API_KEY -e GS_ARTIFACT_BUCKET_NAME=TU_BUCKET -e GOOGLE_APPLICATION_CREDENTIALS=/secrets/gcloud_service_account_key.json -v $(pwd)/.gcloud_service_account_key.json:/secrets/gcloud_service_account_key.json:ro asistente-licitaciones-app:no-auth
```

Esto iniciará la aplicación en el puerto 9000, sin ningún proxy ni autenticación adicional.


### 1. Construir la imagen

Desde la raíz del proyecto, ejecuta:

```bash
docker build -t asistente_licitaciones_app .
```

### 2. Variables y credenciales necesarias

- **GS_ARTIFACT_BUCKET_NAME**: Nombre del bucket de Google Cloud Storage a utilizar.
- **GOOGLE_API_KEY**: Tu API Key de Google Gemini.
- **GOOGLE_APPLICATION_CREDENTIALS**: Ruta al archivo de credenciales de Service Account de Google Cloud (formato JSON). Este archivo debe montarse como volumen seguro en el contenedor.

#### Archivo de credenciales de Google Cloud

Debes generar una clave de Service Account en formato JSON siguiendo la documentación oficial de Google:
- [Crear y administrar claves de cuentas de servicio](https://cloud.google.com/iam/docs/keys-create-delete)

El archivo debe llamarse **`gcloud_service_account_key.json`** y debe ubicarse en la raíz del repositorio. Este archivo será copiado dentro de la imagen Docker en la ruta `/secrets/gcloud_service_account_key.json` durante el proceso de construcción.

> ⚠️ **Advertencia de seguridad:** Al versionar este archivo, cualquier persona con acceso al repositorio podrá autenticarse como esa Service Account. Úsalo solo en entornos controlados y nunca en repositorios públicos. Considera rotar la clave regularmente y restringir los permisos de la Service Account.

### 3. Acceso a la aplicación

Una vez iniciado el contenedor, la aplicación estará disponible en:

```
http://localhost:8000
```

Puedes acceder a las rutas de la API o la interfaz de usuario según la configuración de tu proyecto.

### 4. Notas adicionales

- El archivo `agent/.env` se genera automáticamente en el contenedor a partir de la plantilla `agent/.env.example`, inyectando el valor de `GOOGLE_API_KEY`.
- El contenedor requiere acceso a internet para instalar dependencias y acceder a los servicios de Google Cloud.
- Para entornos de producción, asegúrate de manejar las credenciales de forma segura y nunca incluirlas directamente en la imagen Docker.

## Troubleshooting (Solución de Problemas)

### El contenedor no expone el puerto 8000
Asegúrate de que la imagen esté usando el parámetro `--host 0.0.0.0` en el comando de inicio (esto ya está configurado en el Dockerfile). Accede a la app desde http://localhost:8000.

### El valor de la variable de entorno no se expande correctamente
Si ves errores relacionados con el nombre del bucket o variables vacías, verifica que estés pasando las variables de entorno correctamente en el comando `docker run`.

### Problemas de autenticación con Google Cloud
- Verifica que el archivo de credenciales esté en la ruta correcta y que la variable `GOOGLE_APPLICATION_CREDENTIALS` apunte a `/secrets/gcloud_service_account_key.json` dentro del contenedor.
- El archivo debe montarse como volumen de solo lectura (`:ro`).

### El contenedor no inicia o el puerto está ocupado
Puede haber otro proceso usando el puerto 8000. Libera el puerto o usa otro puerto en el comando `docker run` (por ejemplo, `-p 8080:8000`).

### Ver logs del contenedor
Para ver los logs y diagnosticar problemas de arranque o ejecución:
```bash
docker logs <container_id>
```
O si ejecutas el contenedor en modo interactivo:
```bash
docker run --rm -it ... asistente_licitaciones_app
```

### Otros problemas
- Verifica que tienes acceso a internet desde el contenedor.
- Asegúrate de tener la versión correcta de Docker instalada.
- Si modificas el Dockerfile o dependencias, reconstruye la imagen antes de volver a ejecutar el contenedor.
