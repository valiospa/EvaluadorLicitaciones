"""
Utilidades genéricas para trabajar con artifacts en ADK.

Este módulo proporciona funciones reutilizables para guardar archivos como
artifacts descargables en la interfaz de chat de ADK, siguiendo las mejores
prácticas de la documentación oficial de Google ADK.

Uso típico:
    from agent.tools.artifact_utils import save_file_as_artifact

    # En una función de tool
    result = await save_file_as_artifact(
        tool_context,
        file_path="/tmp/document.docx",
        suffix="_completed"
    )
"""

import os
import logging
from typing import Optional

from google.adk.tools.tool_context import ToolContext
from google.genai import types


# Mapeo de extensiones a MIME types comunes
# Basado en formatos usados en el proyecto y estándares web
MIME_TYPES = {
    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    '.pdf': 'application/pdf',
    '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    '.zip': 'application/zip',
    '.txt': 'text/plain',
    '.csv': 'text/csv',
    '.json': 'application/json',
    '.md': 'text/markdown',
    '.html': 'text/html',
}


async def save_file_as_artifact(
    tool_context: ToolContext,
    file_path: str,
    output_filename: Optional[str] = None,
    suffix: Optional[str] = None
) -> str:
    """
    Guarda un archivo como artifact descargable en la interfaz de chat de ADK.

    Esta es una función genérica que puede ser usada por cualquier agente para
    hacer archivos descargables directamente desde el chat. Detecta automáticamente
    el tipo de archivo basándose en la extensión y maneja errores siguiendo las
    mejores prácticas de la documentación oficial de ADK.

    El archivo se guardará usando el ArtifactService configurado en el Runner
    (típicamente GcsArtifactService para producción). Los artifacts son accesibles
    mediante el callback `load_artifacts` que genera links de descarga automáticamente.

    Args:
        tool_context: Contexto del tool de ADK que proporciona acceso a artifact methods
        file_path: Ruta absoluta al archivo local que se guardará como artifact
        output_filename: Nombre personalizado para el artifact. Si es None, usa el
                        nombre original del archivo (posiblemente con suffix)
        suffix: Sufijo opcional a agregar antes de la extensión (ej: "_completed")
                Ignorado si se proporciona output_filename

    Returns:
        str: Mensaje descriptivo indicando éxito o error. En caso de éxito, incluye:
             - Nombre del archivo guardado
             - Número de versión asignado
             - Tamaño del archivo
             - MIME type detectado
             En caso de error, incluye descripción del problema

    Raises:
        No lanza excepciones - todos los errores se capturan y retornan como mensajes

    Examples:
        # Guardar un documento Word con sufijo
        >>> result = await save_file_as_artifact(
        ...     tool_context,
        ...     "/tmp/formulario.docx",
        ...     suffix="_rellenado"
        ... )
        >>> print(result)
        ✅ Archivo guardado como artifact descargable:
        - Nombre: formulario_rellenado.docx
        - Versión: 1
        ...

        # Guardar con nombre personalizado
        >>> result = await save_file_as_artifact(
        ...     tool_context,
        ...     "/tmp/temp_file.pdf",
        ...     output_filename="Reporte_Final.pdf"
        ... )

    Notes:
        - Requiere que el Runner tenga un ArtifactService configurado (GcsArtifactService
          en producción, InMemoryArtifactService en desarrollo)
        - Si el archivo no existe, retorna mensaje de error sin lanzar excepción
        - Los MIME types son detectados automáticamente; archivos con extensiones
          desconocidas usan 'application/octet-stream'
        - El callback `load_artifacts` debe estar configurado en el agente para
          que los links de descarga aparezcan en el chat
    """
    # Verificar que el archivo existe
    if not os.path.exists(file_path):
        error_msg = f"❌ Error: El archivo no existe en la ruta especificada: {file_path}"
        logging.error(error_msg)
        return error_msg

    # Determinar nombre final del artifact
    if output_filename:
        final_filename = output_filename
    else:
        base_name = os.path.basename(file_path)
        if suffix:
            # Insertar suffix antes de la extensión
            name_parts = base_name.rsplit('.', 1)
            if len(name_parts) == 2:
                final_filename = f"{name_parts[0]}{suffix}.{name_parts[1]}"
            else:
                # Sin extensión, agregar suffix al final
                final_filename = f"{base_name}{suffix}"
        else:
            final_filename = base_name

    # Detectar MIME type basado en extensión
    ext = os.path.splitext(final_filename)[1].lower()
    mime_type = MIME_TYPES.get(ext, 'application/octet-stream')

    try:
        # Leer contenido del archivo
        with open(file_path, 'rb') as f:
            file_bytes = f.read()

        # Crear artifact Part con el contenido binario
        artifact = types.Part.from_bytes(
            data=file_bytes,
            mime_type=mime_type,
        )

        # Guardar artifact - esto puede lanzar ValueError si no hay ArtifactService configurado
        version = await tool_context.save_artifact(
            filename=final_filename,
            artifact=artifact
        )

        # Construir mensaje de éxito
        file_size = os.path.getsize(file_path)
        success_msg = f"""✅ Archivo guardado como artifact descargable:
- Nombre: {final_filename}
- Versión: {version}
- Tamaño: {file_size:,} bytes
- Tipo: {mime_type}

El archivo estará disponible para descarga en la interfaz del chat."""

        logging.info(f"Artifact guardado exitosamente: {final_filename} (versión {version})")
        return success_msg

    except ValueError as e:
        # ArtifactService no está configurado en el Runner
        error_msg = f"""❌ Error: No se pudo guardar el artifact porque el ArtifactService no está configurado.

Detalles técnicos: {str(e)}

Verifica que el Runner tenga configurado --artifact_service_uri al iniciar la aplicación."""
        logging.error(f"ArtifactService no configurado: {e}")
        return error_msg

    except Exception as e:
        # Otros errores (storage, permisos, etc.)
        error_msg = f"""❌ Error inesperado al guardar el artifact: {str(e)}

El archivo existe pero no se pudo guardar. Posibles causas:
- Problemas de permisos en el storage
- Problemas de red (si usa GcsArtifactService)
- Corrupción del archivo
- Falta de espacio en el storage"""
        logging.error(f"Error inesperado al guardar artifact '{final_filename}': {e}")
        return error_msg
