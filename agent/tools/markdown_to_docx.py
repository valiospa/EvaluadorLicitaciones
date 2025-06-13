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
        files = "\n".join(
            [
                f"- [{file['filename']}]({file['artifact'].data})"
                for file in downloadable_files
            ]
        )
        modified_tool_response[
            "result"
        ] = f"""
        Formularios Entregables

        Se han generado los siguientes formularios en formato DOCX para descargar:

        {files}

        Puede descargar estos archivos para completar los formularios.
        """

        logging.info(f"Modificado tool response: {modified_tool_response}")

    return tool_response
