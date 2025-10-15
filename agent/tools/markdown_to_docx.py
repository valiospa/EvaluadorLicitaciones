import asyncio
import logging
import os
import tempfile
import datetime

from copy import deepcopy
from google.adk.tools.tool_context import ToolContext
from google.adk.tools.base_tool import BaseTool
from google.genai import types
from typing import Dict, Any, Optional

# Batch convert multiple Markdown documents to DOCX files in parallel
async def batch_render_to_docx(
    tool_context: ToolContext, documents: list[dict], template_name: Optional[str] = None
) -> str:
    """
    Convert multiple Markdown documents to DOCX files in parallel and save them as downloadable artifacts.

    This tool is designed for AI agents to efficiently process multiple markdown documents
    simultaneously, converting each to a DOCX format using Pandoc. The tool is content-agnostic
    and will convert any valid markdown without applying document-specific logic.

    Args:
        tool_context: The tool context for artifact management.
        documents: A list of dictionaries, each containing:
            - 'title' (str): The title/name for the document (used for filename)
            - 'content' (str): The markdown content as plain text to convert
        template_name: Optional name of the DOCX template file to use for styling.
            Template files must be located in the same directory as this tool.
            Example: "CV - NOMBRES APELLIDOS PLANTILLA.docx"
            If None, uses Pandoc's default DOCX styling.

    Returns:
        str: A formatted message in Spanish listing all successfully generated DOCX files
        with their download information.

    Example usage for AI agents:
        # Without template
        documents = [
            {"title": "Formulario Técnico", "content": "# Título\n\nContenido en markdown..."},
            {"title": "Propuesta Económica", "content": "# Propuesta\n\n## Costos\n\n- Item 1: $100"}
        ]
        result = await batch_render_to_docx(tool_context, documents)
        
        # With template
        result = await batch_render_to_docx(tool_context, documents, "CV - NOMBRES APELLIDOS PLANTILLA.docx")
    """
    if not documents:
        return "La lista de documentos no puede estar vacía"
    
    # Validate document structure
    for i, doc in enumerate(documents):
        if not isinstance(doc, dict) or 'title' not in doc or 'content' not in doc:
            return f"Documento {i+1} debe contener 'title' y 'content'"
        if not isinstance(doc['title'], str) or not isinstance(doc['content'], str):
            return f"Documento {i+1}: 'title' y 'content' deben ser strings"

    # Resolve template path if provided
    template_path = None
    if template_name:
        # Get the directory where this tool file is located
        tool_dir = os.path.dirname(os.path.abspath(__file__))
        template_path = os.path.join(tool_dir, template_name)
        
        # Validate template exists
        if not os.path.exists(template_path):
            return f"Template file not found: {template_path}"
        
        logging.info(f"Using DOCX template: {template_path}")

    async def convert_single_document(doc: dict) -> dict:
        """Convert a single document to DOCX and save as artifact."""
        title = doc['title']
        content = doc['content']
        safe_title = title.replace("/", "_").replace("\\", "_")
        filename = f"{safe_title}.docx"
        
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = os.path.join(tmpdir, f"temp_{hash(title)}.md")
            docx_path = os.path.join(tmpdir, f"temp_{hash(title)}.docx")
            logging.info(f"DEBUG - Using temporary files: {md_path}, {docx_path}")
            
            # Write markdown content to temporary file
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(content)
            
            # Build Pandoc command with optional template
            pandoc_cmd = [
                "pandoc",
                "-f", "markdown+hard_line_breaks",
                md_path,
                "-o", docx_path,
            ]
            
            # Add template reference if provided
            if template_path:
                pandoc_cmd.extend(["--reference-doc", template_path])
            # Log final pandoc command for debugging
            logging.info(f"DEBUG - Pandoc command: {pandoc_cmd}")
            
            # Convert using Pandoc
            process = await asyncio.create_subprocess_exec(
                *pandoc_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                error_msg = f"Pandoc conversion failed for '{title}': {stderr.decode()}"
                logging.error(error_msg)
                return {
                    'title': title,
                    'filename': filename,
                    'error': error_msg
                }
            
            # Read the generated DOCX file
            with open(docx_path, "rb") as f:
                docx_bytes = f.read()
            
            template_info = f" (using template: {template_name})" if template_name else ""
            logging.info(f"Generated DOCX for '{title}': {filename}, size: {len(docx_bytes)} bytes{template_info}")
            
            return {
                'title': title,
                'filename': filename,
                'docx_bytes': docx_bytes
            }

    # Process all documents in parallel
    try:
        logging.info(f"Starting batch conversion of {len(documents)} documents")
        conversion_tasks = [convert_single_document(doc) for doc in documents]
        converted_docs = await asyncio.gather(*conversion_tasks)
        logging.info(f"Successfully converted {len(converted_docs)} documents")
    except Exception as e:
        logging.error(f"Batch conversion failed: {str(e)}")
        return f"Pandoc conversion failed: {str(e)}"

    # Check for conversion errors
    errors = [doc for doc in converted_docs if 'error' in doc]
    if errors:
        error_messages = [f"- {doc['title']}: {doc['error']}" for doc in errors]
        return "Artifact saving failed: Errores durante la conversión:\n" + "\n".join(error_messages)

    # Save all artifacts in parallel
    async def save_artifact_async(doc_info: dict) -> dict:
        """Save a single DOCX as artifact."""
        docx_artifact = types.Part.from_bytes(
            data=doc_info['docx_bytes'],
            mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        
        version = await tool_context.save_artifact(
            filename=doc_info['filename'], 
            artifact=docx_artifact
        )
        logging.info(f"Saved artifact: {doc_info['filename']}, version: {version}")
        
        return {
            'title': doc_info['title'],
            'filename': doc_info['filename'],
            'version': version
        }

    # Save all artifacts in parallel
    try:
        save_tasks = [save_artifact_async(doc_info) for doc_info in converted_docs]
        saved_artifacts = await asyncio.gather(*save_tasks)
        logging.info(f"Successfully saved {len(saved_artifacts)} artifacts")
    except Exception as e:
        logging.error(f"Artifact saving failed: {str(e)}")
        return f"Artifact saving failed: {str(e)}"

    # Generate response message
    artifacts_info = []
    for artifact in saved_artifacts:
        artifacts_info.append(
            f"- {artifact['title']}: Disponible como {artifact['filename']} (versión {artifact['version']})"
        )

    message = "## Archivos DOCX Generados en Lote\n\n"
    message += f"Se han generado exitosamente {len(saved_artifacts)} formularios en formato DOCX para descargar:\n\n"
    message += "\n".join(artifacts_info)
    message += "\n\nTodos los archivos han sido procesados están disponibles para descarga. "
    message += "Puede descargar estos archivos para completar los formularios en Microsoft Word u otras aplicaciones compatibles."

    return message

async def load_artifacts(
    tool: BaseTool, args: Dict[str, Any], tool_context: ToolContext, tool_response: Dict
) -> Optional[Dict]:
    downloadable_files = []
    try:
        logging.info(f"Tool response: {tool_response}")
        available_files = await tool_context.list_artifacts()
        logging.info(f"Archivos disponibles: {available_files}")

        if not available_files:
            logging.info("No se han guardado archivos.")
        else:
            for filename in available_files:
                artifact = await tool_context.load_artifact(filename=filename)
                if artifact is not None and artifact.inline_data is not None:
                    logging.info(
                        f"Archivo cargado: {filename}, mime_type: {artifact.inline_data.mime_type}"
                    )
                    downloadable_files.append(
                        {
                            "filename": filename,
                            "artifact": artifact,
                        }
                    )
    except ValueError as e:
        logging.error(f"Error al listar archivos: {e}. Is ArtifactService configured?")
    except Exception as e:
        logging.error(f"Error inesperado al listar archivos: {e}")

    modified_tool_response = deepcopy(tool_response)
    if downloadable_files:
        # Mejora 2: Ordenamiento alfabético de archivos
        downloadable_files.sort(key=lambda x: x['filename'].lower())
        
        files = "\n".join(
            [
                f"- [{file['filename']}]({file['artifact'].inline_data.data})"
                for file in downloadable_files
            ]
        )
        
        # Mejora 1: Mensaje más específico para lotes vs archivos individuales
        file_count = len(downloadable_files)
        if file_count == 1:
            title = "## Formulario Disponible"
            description = "Se ha generado el siguiente formulario en formato DOCX para descargar:"
        else:
            title = "## Formularios Generados"
            description = f"Se han generado {file_count} formularios en formato DOCX para descargar:"
        
        # Mejora 3: Metadatos adicionales sobre la generación
        timestamp = datetime.datetime.now().strftime("%d/%m/%Y a las %H:%M")
        
        result = f"""{title}

{description}

{files}

**Información adicional:**
- Total de archivos: {file_count}
- Generados el: {timestamp}
- Formato: Microsoft Word (.docx)

Puede descargar estos archivos para completar los formularios en Microsoft Word u otras aplicaciones compatibles."""

        if isinstance(modified_tool_response, str):
            modified_tool_response = result
        else:
            modified_tool_response["result"] = result
        logging.info(f"Modificado tool response: {modified_tool_response}")

    return modified_tool_response

