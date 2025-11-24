"""
Herramientas para interactuar con Google Drive.

Permite descargar y subir documentos Word desde/hacia Google Drive
utilizando las credenciales del service account configurado.
"""

import os
import io
from typing import Optional
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload
from google.adk.tools.tool_context import ToolContext


# Scopes necesarios para leer y escribir en Google Drive
SCOPES = [
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/drive.file'
]


def _get_drive_service():
    """
    Crea y retorna un cliente de Google Drive usando las credenciales del service account.

    Returns:
        Resource: Cliente de Google Drive API

    Raises:
        FileNotFoundError: Si no se encuentra el archivo de credenciales
        Exception: Si hay un error al autenticarse
    """
    creds_path = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS')
    if not creds_path:
        raise ValueError("Variable de entorno GOOGLE_APPLICATION_CREDENTIALS no configurada")

    if not os.path.exists(creds_path):
        raise FileNotFoundError(f"Archivo de credenciales no encontrado: {creds_path}")

    credentials = service_account.Credentials.from_service_account_file(
        creds_path,
        scopes=SCOPES
    )

    service = build('drive', 'v3', credentials=credentials)
    return service


async def descargar_documento_word(
    tool_context: ToolContext,
    file_id: str,
    nombre_local: Optional[str] = None
) -> str:
    """
    Descarga un documento Word desde Google Drive.

    Args:
        tool_context: Contexto de la herramienta ADK
        file_id: ID del archivo en Google Drive (puede ser el ID completo o extraído de una URL)
        nombre_local: Nombre opcional para el archivo local. Si no se proporciona,
                     se usa el nombre original del archivo en Drive.

    Returns:
        str: Ruta al archivo descargado localmente

    Raises:
        Exception: Si hay un error al descargar el archivo
    """
    try:
        # Limpiar el file_id en caso de que venga en formato de URL
        if '/d/' in file_id:
            file_id = file_id.split('/d/')[1].split('/')[0]

        service = _get_drive_service()

        # Obtener metadata del archivo para conocer su nombre
        file_metadata = service.files().get(fileId=file_id, fields='name,mimeType').execute()
        file_name = nombre_local or file_metadata.get('name', f'{file_id}.docx')
        mime_type = file_metadata.get('mimeType', '')

        # Verificar que sea un documento Word
        if 'word' not in mime_type.lower() and not file_name.endswith('.docx'):
            return f"⚠️ Advertencia: El archivo '{file_name}' podría no ser un documento Word (tipo MIME: {mime_type})"

        # Crear directorio temporal si no existe
        temp_dir = '/tmp/drive_downloads'
        os.makedirs(temp_dir, exist_ok=True)

        # Ruta completa del archivo local
        local_path = os.path.join(temp_dir, file_name)

        # Descargar el archivo
        request = service.files().get_media(fileId=file_id)
        fh = io.FileIO(local_path, 'wb')
        downloader = MediaIoBaseDownload(fh, request)

        done = False
        while not done:
            status, done = downloader.next_chunk()

        fh.close()

        return f"✅ Documento descargado exitosamente:\n- Nombre: {file_name}\n- Ruta local: {local_path}\n- Tamaño: {os.path.getsize(local_path)} bytes"

    except Exception as e:
        return f"❌ Error al descargar el documento desde Google Drive: {str(e)}"


async def subir_documento_word(
    tool_context: ToolContext,
    ruta_local: str,
    file_id_original: Optional[str] = None,
    nombre_destino: Optional[str] = None,
    agregar_sufijo: str = "_rellenado"
) -> str:
    """
    Sube un documento Word a Google Drive.

    Args:
        tool_context: Contexto de la herramienta ADK
        ruta_local: Ruta al archivo local que se va a subir
        file_id_original: ID del archivo original en Drive. Si se proporciona,
                         el nuevo archivo se creará en la misma carpeta.
        nombre_destino: Nombre opcional para el archivo en Drive. Si no se proporciona,
                       se usa el nombre del archivo local.
        agregar_sufijo: Sufijo a agregar al nombre del archivo (default: "_rellenado")

    Returns:
        str: Mensaje con el resultado de la operación y el ID del archivo subido

    Raises:
        Exception: Si hay un error al subir el archivo
    """
    try:
        if not os.path.exists(ruta_local):
            return f"❌ Error: El archivo local no existe: {ruta_local}"

        service = _get_drive_service()

        # Determinar el nombre del archivo destino
        if nombre_destino:
            file_name = nombre_destino
        else:
            base_name = os.path.basename(ruta_local)
            # Agregar sufijo antes de la extensión
            name_parts = base_name.rsplit('.', 1)
            if len(name_parts) == 2:
                file_name = f"{name_parts[0]}{agregar_sufijo}.{name_parts[1]}"
            else:
                file_name = f"{base_name}{agregar_sufijo}"

        # Metadata del archivo
        file_metadata = {
            'name': file_name,
            'mimeType': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        }

        # Si se proporciona file_id_original, obtener su carpeta padre
        if file_id_original:
            try:
                # Limpiar el file_id en caso de que venga en formato de URL
                if '/d/' in file_id_original:
                    file_id_original = file_id_original.split('/d/')[1].split('/')[0]

                original_file = service.files().get(
                    fileId=file_id_original,
                    fields='parents'
                ).execute()

                parents = original_file.get('parents', [])
                if parents:
                    file_metadata['parents'] = parents
            except Exception as e:
                # Si no se puede obtener la carpeta padre, continuar sin ella
                pass

        # Preparar el archivo para subir
        media = MediaFileUpload(
            ruta_local,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            resumable=True
        )

        # Subir el archivo
        file = service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id,name,webViewLink'
        ).execute()

        file_id = file.get('id')
        web_link = file.get('webViewLink', 'N/A')

        # Guardar el ID del archivo en el contexto para referencia futura
        return f"""✅ Documento subido exitosamente a Google Drive:
- Nombre: {file_name}
- File ID: {file_id}
- Link: {web_link}
- Tamaño: {os.path.getsize(ruta_local)} bytes"""

    except Exception as e:
        return f"❌ Error al subir el documento a Google Drive: {str(e)}"


async def listar_archivos_drive(
    tool_context: ToolContext,
    carpeta_id: Optional[str] = None,
    query: Optional[str] = None,
    max_resultados: int = 10
) -> str:
    """
    Lista archivos en Google Drive.

    Args:
        tool_context: Contexto de la herramienta ADK
        carpeta_id: ID de la carpeta a listar. Si es None, lista archivos de "Mi unidad"
        query: Query opcional para filtrar archivos (formato de Google Drive API)
        max_resultados: Número máximo de resultados a retornar

    Returns:
        str: Lista formateada de archivos encontrados
    """
    try:
        service = _get_drive_service()

        # Construir query
        if query:
            search_query = query
        elif carpeta_id:
            search_query = f"'{carpeta_id}' in parents and trashed=false"
        else:
            search_query = "trashed=false"

        # Buscar archivos
        results = service.files().list(
            q=search_query,
            pageSize=max_resultados,
            fields='files(id, name, mimeType, modifiedTime, size)',
            orderBy='modifiedTime desc'
        ).execute()

        files = results.get('files', [])

        if not files:
            return "📁 No se encontraron archivos que coincidan con los criterios de búsqueda."

        output = f"📁 Se encontraron {len(files)} archivo(s):\n\n"
        for i, file in enumerate(files, 1):
            file_name = file.get('name', 'Sin nombre')
            file_id = file.get('id', 'N/A')
            mime_type = file.get('mimeType', 'N/A')
            size = file.get('size', 'N/A')
            modified = file.get('modifiedTime', 'N/A')

            output += f"{i}. {file_name}\n"
            output += f"   - ID: {file_id}\n"
            output += f"   - Tipo: {mime_type}\n"
            output += f"   - Tamaño: {size} bytes\n"
            output += f"   - Modificado: {modified}\n\n"

        return output

    except Exception as e:
        return f"❌ Error al listar archivos de Google Drive: {str(e)}"
