import io
import copy
import re
from typing import List, Dict, Optional
import markdown
from docx import Document
from docx.shared import Pt, RGBColor
from google.adk.tools.tool_context import ToolContext
from google.genai import types
import logging
from google.adk.tools.base_tool import BaseTool
from typing import Dict, Any, Optional


class MarkdownToDocxConverter:
    """Utility class to convert Markdown text to a DOCX document."""

    @staticmethod
    def extract_forms(md_content: str) -> List[Dict[str, str]]:
        """
        Extract form names and content from a markdown string.
        Returns a list of dictionaries with 'title' and 'content' keys.
        """
        # Pattern to match form titles (assumes they are in H2 or H3 format)
        forms = []

        # Split by headers (## or ###)
        header_pattern = r"(#{2,3}\s+.*?)(?=#{2,3}|\Z)"
        sections = re.findall(header_pattern, md_content, re.DOTALL)

        for section in sections:
            # Extract the title and content
            title_match = re.match(r"(#{2,3}\s+)(.*)", section)
            if title_match:
                title = title_match.group(2).strip()
                # Remove the title from the content
                content = re.sub(r"^#{2,3}\s+.*?\n", "", section, 1).strip()

                # Only add non-empty forms
                if content:
                    forms.append({"title": title, "content": content})

        return forms

    @staticmethod
    def md_to_docx(md_content: str, title: Optional[str] = None) -> bytes:
        """
        Convert markdown content to a DOCX file.
        Returns the DOCX file as bytes.
        """
        # Convert markdown to HTML
        html = markdown.markdown(md_content)

        # Create a new document
        doc = Document()

        # Add title if provided
        if title:
            title_para = doc.add_heading(title, level=1)
            # Format title
            for run in title_para.runs:
                run.font.size = Pt(16)
                run.font.bold = True

        # Very simple conversion - split by paragraphs and add to document
        # This is a basic implementation, a more robust solution would parse HTML properly
        paragraphs = html.split("<p>")
        for para in paragraphs[1:]:  # Skip the first empty split
            # Remove closing </p> tag
            para = para.replace("</p>", "")
            # Remove other HTML tags (simple approach)
            para = re.sub(r"<[^>]+>", "", para).strip()
            if para:
                doc.add_paragraph(para)

        # Save the document to a BytesIO object
        docx_bytes = io.BytesIO()
        doc.save(docx_bytes)
        docx_bytes.seek(0)

        return docx_bytes.getvalue()


# Define the tool function to convert markdown forms to DOCX
async def convert_to_docx(
    tool_context: ToolContext, forms: List[Dict[str, str]]
) -> str:
    """
    Convert the Markdown forms to DOCX files and save them as artifacts.

    Args:
        tool_context: The tool context.
        forms: List of dictionaries containing the title and content of each form. Each dictionary should have the following keys:
            - title: The title of the form.
            - content: The content of the form.

    Returns:
        A message indicating the status of the conversion.
    """
    # Convert each form to a DOCX file and save as an artifact
    artifacts_info = []

    for form in forms:
        title = form["title"]
        content = form["content"]

        # Generate a sanitized filename
        filename = f"{title.lower().replace(' ', '_')}.docx"

        # Convert to DOCX
        docx_bytes = MarkdownToDocxConverter.md_to_docx(content, title)
        logging.info(f"Generated DOCX for form: {title}, size: {len(docx_bytes)} bytes")

        # Create artifact
        docx_artifact = types.Part.from_bytes(
            data=docx_bytes,
            mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

        # Save the artifact
        version = await tool_context.save_artifact(
            filename=filename, artifact=docx_artifact
        )
        logging.info(f"Saved artifact: {filename}, version: {version}")

        artifacts_info.append(f"- {title}: Available as {filename} (version {version})")

    # Return message with information about the artifacts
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
    try:
        logging.info(f"Tool response: {tool_response}")
        available_files = tool_context.list_artifacts()
        logging.info(f"Archivos disponibles: {available_files}")

        downloadable_files = []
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
