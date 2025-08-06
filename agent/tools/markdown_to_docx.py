import asyncio
import logging
import os
import tempfile
import copy

from google.adk.tools.tool_context import ToolContext
from google.adk.tools.base_tool import BaseTool
from google.genai import types
from typing import Dict, Any, Optional


# Convert a Markdown form to a DOCX file and save it as a downloadable artifact using Pandoc
async def convert_to_docx(
    tool_context: ToolContext, form_content: str, title: str
) -> str:
    """
    Convert a Markdown form to a DOCX file and save it as a downloadable artifact.

    Args:
        tool_context: The tool context.
        form_content: The Markdown content of the form.
        title: The title of the form.

    Returns:
        A message indicating the status of the conversion.
    """
    artifacts_info = []
    filename = f"{title.lower().replace(' ', '_')}.docx"

    # Convert to DOCX using Pandoc
    with tempfile.TemporaryDirectory() as tmpdir:
        md_path = os.path.join(tmpdir, f"{filename.lower().replace(' ', '_')}.md")
        docx_path = os.path.join(tmpdir, f"{filename.lower().replace(' ', '_')}.docx")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(form_content)
        process = await asyncio.create_subprocess_exec(
            "pandoc",
            md_path,
            "-o",
            docx_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
        if process.returncode != 0:
            logging.error(f"Pandoc conversion failed: {stderr.decode()}")
            raise RuntimeError(f"Pandoc conversion failed: {stderr.decode()}")
        with open(docx_path, "rb") as f:
            docx_bytes = f.read()
        logging.info(f"Generated DOCX for form: {filename}, size: {len(docx_bytes)} bytes")

    docx_artifact = types.Part.from_bytes(
        data=docx_bytes,
        mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )

    version = await tool_context.save_artifact(
        filename=filename, artifact=docx_artifact
    )
    logging.info(f"Saved artifact: {filename}, version: {version}")

    artifacts_info.append(f"- {filename}: Available as {filename} (version {version})")

    message = "## Archivos DOCX Disponibles\n\n"
    message += (
        "Se han generado los siguientes formularios en formato DOCX para descargar:\n\n"
    )
    message += "\n".join(artifacts_info)
    message += "\n\nPuede descargar estos archivos para completar los formularios en Microsoft Word u otras aplicaciones compatibles."

    return message


async def load_artifacts(
    tool: BaseTool, args: Dict[str, Any], tool_context: ToolContext, tool_response: Dict
) -> Optional[Dict]:
    downloadable_files = []
    try:
        logging.info(f"Tool response: {tool_response}")
        available_files = tool_context.list_artifacts()
        logging.info(f"Archivos disponibles: {available_files}")

        if not available_files:
            logging.info("No se han guardado archivos.")
        else:
            for filename in available_files:
                artifact = tool_context.load_artifact(filename=filename)
                logging.info(
                    f"Archivo cargado: {filename}, version: {artifact.version}, mime_type: {artifact.mime_type}"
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

    modified_tool_response = copy.deepcopy(tool_response)
    if downloadable_files:
        # Mejora 2: Ordenamiento alfabético de archivos
        downloadable_files.sort(key=lambda x: x['filename'].lower())
        
        files = "\n".join(
            [
                f"- [{file['filename']}]({file['artifact'].data})"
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
        import datetime
        timestamp = datetime.datetime.now().strftime("%d/%m/%Y a las %H:%M")
        
        modified_tool_response[
            "result"
        ] = f"""{title}

{description}

{files}

**Información adicional:**
- Total de archivos: {file_count}
- Generados el: {timestamp}
- Formato: Microsoft Word (.docx)

Puede descargar estos archivos para completar los formularios en Microsoft Word u otras aplicaciones compatibles."""

        logging.info(f"Modificado tool response: {modified_tool_response}")

    return tool_response


# Batch convert multiple Markdown documents to DOCX files in parallel
async def batch_render_to_docx(
    tool_context: ToolContext, documents: list[dict]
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

    Returns:
        str: A formatted message in Spanish listing all successfully generated DOCX files
        with their download information.

    Example usage for AI agents:
        documents = [
            {"title": "Formulario Técnico", "content": "# Título\n\nContenido en markdown..."},
            {"title": "Propuesta Económica", "content": "# Propuesta\n\n## Costos\n\n- Item 1: $100"}
        ]
        result = await batch_render_to_docx(tool_context, documents)

    Raises:
        RuntimeError: If Pandoc conversion fails for any document
        ValueError: If documents list is empty or contains invalid structure
    """
    if not documents:
        raise ValueError("La lista de documentos no puede estar vacía")
    
    # Validate document structure
    for i, doc in enumerate(documents):
        if not isinstance(doc, dict) or 'title' not in doc or 'content' not in doc:
            raise ValueError(f"Documento {i+1} debe contener 'title' y 'content'")
        if not isinstance(doc['title'], str) or not isinstance(doc['content'], str):
            raise ValueError(f"Documento {i+1}: 'title' y 'content' deben ser strings")

    async def convert_single_document(doc: dict) -> dict:
        """Convert a single document to DOCX and save as artifact."""
        title = doc['title']
        content = doc['content']
        filename = f"{title.lower().replace(' ', '_').replace('/', '_')}.docx"
        
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = os.path.join(tmpdir, f"temp_{hash(title)}.md")
            docx_path = os.path.join(tmpdir, f"temp_{hash(title)}.docx")
            
            # Write markdown content to temporary file
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(content)
            
            # Convert using Pandoc
            process = await asyncio.create_subprocess_exec(
                "pandoc",
                md_path,
                "-o",
                docx_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                error_msg = f"Pandoc conversion failed for '{title}': {stderr.decode()}"
                logging.error(error_msg)
                raise RuntimeError(error_msg)
            
            # Read the generated DOCX file
            with open(docx_path, "rb") as f:
                docx_bytes = f.read()
            
            logging.info(f"Generated DOCX for '{title}': {filename}, size: {len(docx_bytes)} bytes")
            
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
        raise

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
        raise

    # Generate response message
    artifacts_info = []
    for artifact in saved_artifacts:
        artifacts_info.append(
            f"- {artifact['title']}: Disponible como {artifact['filename']} (versión {artifact['version']})"
        )

    message = "## Archivos DOCX Generados en Lote\n\n"
    message += f"Se han generado exitosamente {len(saved_artifacts)} formularios en formato DOCX para descargar:\n\n"
    message += "\n".join(artifacts_info)
    message += "\n\nTodos los archivos han sido procesados en paralelo y están disponibles para descarga. "
    message += "Puede descargar estos archivos para completar los formularios en Microsoft Word u otras aplicaciones compatibles."

    return message
