"""
Tests para las utilidades de artifacts (artifact_utils.py).

Para ejecutar: uv run pytest agent/tools/test_artifact_utils.py -v
"""

import pytest
import tempfile
import os
from unittest.mock import AsyncMock, MagicMock, patch
from google.genai import types

from agent.tools.artifact_utils import save_file_as_artifact, MIME_TYPES


class TestSaveFileAsArtifact:
    """Tests para la función save_file_as_artifact."""

    @pytest.fixture
    def mock_tool_context(self):
        """Fixture que proporciona un mock del ToolContext."""
        context = AsyncMock()
        context.save_artifact = AsyncMock(return_value=1)  # Retorna versión 1 por defecto
        return context

    @pytest.fixture
    def temp_docx_file(self):
        """Fixture que crea un archivo DOCX temporal para testing."""
        with tempfile.NamedTemporaryFile(mode='wb', suffix='.docx', delete=False) as f:
            # Escribir contenido de ejemplo (no es un DOCX real, pero suficiente para tests)
            f.write(b'Fake DOCX content for testing')
            temp_path = f.name

        yield temp_path

        # Cleanup
        if os.path.exists(temp_path):
            os.unlink(temp_path)

    @pytest.fixture
    def temp_pdf_file(self):
        """Fixture que crea un archivo PDF temporal para testing."""
        with tempfile.NamedTemporaryFile(mode='wb', suffix='.pdf', delete=False) as f:
            f.write(b'%PDF-1.4 fake pdf content')
            temp_path = f.name

        yield temp_path

        # Cleanup
        if os.path.exists(temp_path):
            os.unlink(temp_path)

    @pytest.mark.asyncio
    async def test_save_file_as_artifact_success_docx(self, mock_tool_context, temp_docx_file):
        """Verifica que se puede guardar un archivo DOCX exitosamente."""
        result = await save_file_as_artifact(
            mock_tool_context,
            temp_docx_file
        )

        # Verificar que el resultado es un mensaje de éxito
        assert "✅ Archivo guardado" in result
        assert "Versión: 1" in result
        assert ".docx" in result

        # Verificar que se llamó save_artifact con los parámetros correctos
        mock_tool_context.save_artifact.assert_called_once()
        call_args = mock_tool_context.save_artifact.call_args

        # Verificar filename
        filename = call_args.kwargs['filename']
        assert filename.endswith('.docx')

        # Verificar que el artifact es un Part con el MIME type correcto
        artifact = call_args.kwargs['artifact']
        assert isinstance(artifact, types.Part)
        assert artifact.inline_data.mime_type == MIME_TYPES['.docx']

    @pytest.mark.asyncio
    async def test_save_file_as_artifact_with_suffix(self, mock_tool_context, temp_docx_file):
        """Verifica que el suffix se aplica correctamente."""
        suffix = "_rellenado"
        result = await save_file_as_artifact(
            mock_tool_context,
            temp_docx_file,
            suffix=suffix
        )

        # Verificar éxito
        assert "✅ Archivo guardado" in result

        # Verificar que el filename incluye el suffix
        call_args = mock_tool_context.save_artifact.call_args
        filename = call_args.kwargs['filename']
        assert suffix in filename
        assert filename.endswith('.docx')
        # Formato esperado: "nombre_rellenado.docx"
        assert "_rellenado.docx" in filename

    @pytest.mark.asyncio
    async def test_save_file_as_artifact_with_custom_filename(self, mock_tool_context, temp_docx_file):
        """Verifica que se puede usar un nombre personalizado."""
        custom_name = "MiDocumentoCustom.docx"
        result = await save_file_as_artifact(
            mock_tool_context,
            temp_docx_file,
            output_filename=custom_name
        )

        # Verificar éxito
        assert "✅ Archivo guardado" in result
        assert custom_name in result

        # Verificar que se usó el nombre personalizado
        call_args = mock_tool_context.save_artifact.call_args
        filename = call_args.kwargs['filename']
        assert filename == custom_name

    @pytest.mark.asyncio
    async def test_save_file_as_artifact_custom_filename_ignores_suffix(self, mock_tool_context, temp_docx_file):
        """Verifica que el suffix es ignorado cuando se proporciona output_filename."""
        custom_name = "Custom.docx"
        result = await save_file_as_artifact(
            mock_tool_context,
            temp_docx_file,
            output_filename=custom_name,
            suffix="_ignorado"  # Este debería ser ignorado
        )

        # Verificar que se usó el nombre personalizado sin el suffix
        call_args = mock_tool_context.save_artifact.call_args
        filename = call_args.kwargs['filename']
        assert filename == custom_name
        assert "_ignorado" not in filename

    @pytest.mark.asyncio
    async def test_save_file_as_artifact_different_mime_types(self, mock_tool_context, temp_pdf_file):
        """Verifica que se detecta correctamente el MIME type para diferentes formatos."""
        result = await save_file_as_artifact(
            mock_tool_context,
            temp_pdf_file
        )

        # Verificar éxito
        assert "✅ Archivo guardado" in result

        # Verificar MIME type correcto para PDF
        call_args = mock_tool_context.save_artifact.call_args
        artifact = call_args.kwargs['artifact']
        assert artifact.inline_data.mime_type == MIME_TYPES['.pdf']
        assert artifact.inline_data.mime_type == 'application/pdf'

    @pytest.mark.asyncio
    async def test_save_file_as_artifact_unknown_extension(self, mock_tool_context):
        """Verifica el comportamiento con extensiones desconocidas."""
        # Crear archivo con extensión desconocida
        with tempfile.NamedTemporaryFile(mode='wb', suffix='.xyz', delete=False) as f:
            f.write(b'unknown format content')
            temp_path = f.name

        try:
            result = await save_file_as_artifact(
                mock_tool_context,
                temp_path
            )

            # Verificar éxito
            assert "✅ Archivo guardado" in result

            # Verificar que usa el MIME type por defecto
            call_args = mock_tool_context.save_artifact.call_args
            artifact = call_args.kwargs['artifact']
            assert artifact.inline_data.mime_type == 'application/octet-stream'

        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    @pytest.mark.asyncio
    async def test_save_file_as_artifact_file_not_found(self, mock_tool_context):
        """Verifica el manejo de error cuando el archivo no existe."""
        non_existent_path = "/tmp/archivo_que_no_existe_12345.docx"

        result = await save_file_as_artifact(
            mock_tool_context,
            non_existent_path
        )

        # Verificar mensaje de error
        assert "❌ Error" in result
        assert "no existe" in result
        assert non_existent_path in result

        # Verificar que NO se llamó save_artifact
        mock_tool_context.save_artifact.assert_not_called()

    @pytest.mark.asyncio
    async def test_save_file_as_artifact_value_error(self, mock_tool_context, temp_docx_file):
        """Verifica el manejo de ValueError (ArtifactService no configurado)."""
        # Configurar mock para lanzar ValueError
        mock_tool_context.save_artifact.side_effect = ValueError(
            "ArtifactService not configured"
        )

        result = await save_file_as_artifact(
            mock_tool_context,
            temp_docx_file
        )

        # Verificar mensaje de error específico
        assert "❌ Error" in result
        assert "ArtifactService no está configurado" in result
        assert "--artifact_service_uri" in result

    @pytest.mark.asyncio
    async def test_save_file_as_artifact_generic_exception(self, mock_tool_context, temp_docx_file):
        """Verifica el manejo de excepciones genéricas (storage errors, etc)."""
        # Configurar mock para lanzar excepción genérica
        mock_tool_context.save_artifact.side_effect = Exception(
            "Storage connection failed"
        )

        result = await save_file_as_artifact(
            mock_tool_context,
            temp_docx_file
        )

        # Verificar mensaje de error genérico
        assert "❌ Error inesperado" in result
        assert "Storage connection failed" in result

    @pytest.mark.asyncio
    async def test_save_file_as_artifact_file_without_extension(self, mock_tool_context):
        """Verifica el comportamiento con archivos sin extensión."""
        # Crear archivo sin extensión
        with tempfile.NamedTemporaryFile(mode='wb', suffix='', delete=False) as f:
            f.write(b'content without extension')
            temp_path = f.name

        try:
            result = await save_file_as_artifact(
                mock_tool_context,
                temp_path,
                suffix="_sufijo"
            )

            # Verificar éxito
            assert "✅ Archivo guardado" in result

            # Verificar que el suffix se agregó correctamente
            call_args = mock_tool_context.save_artifact.call_args
            filename = call_args.kwargs['filename']
            assert filename.endswith("_sufijo")

        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    @pytest.mark.asyncio
    async def test_save_file_as_artifact_returns_version_number(self, mock_tool_context, temp_docx_file):
        """Verifica que la versión retornada por save_artifact aparece en el mensaje."""
        # Configurar mock para retornar versión específica
        expected_version = 42
        mock_tool_context.save_artifact.return_value = expected_version

        result = await save_file_as_artifact(
            mock_tool_context,
            temp_docx_file
        )

        # Verificar que la versión aparece en el mensaje
        assert "✅ Archivo guardado" in result
        assert f"Versión: {expected_version}" in result

    @pytest.mark.asyncio
    async def test_save_file_as_artifact_includes_file_size(self, mock_tool_context, temp_docx_file):
        """Verifica que el tamaño del archivo se incluye en el mensaje de éxito."""
        result = await save_file_as_artifact(
            mock_tool_context,
            temp_docx_file
        )

        # Verificar que incluye información de tamaño
        assert "✅ Archivo guardado" in result
        assert "Tamaño:" in result
        assert "bytes" in result

    @pytest.mark.asyncio
    async def test_save_file_as_artifact_includes_mime_type(self, mock_tool_context, temp_docx_file):
        """Verifica que el MIME type se incluye en el mensaje de éxito."""
        result = await save_file_as_artifact(
            mock_tool_context,
            temp_docx_file
        )

        # Verificar que incluye información del tipo
        assert "✅ Archivo guardado" in result
        assert "Tipo:" in result
        assert MIME_TYPES['.docx'] in result


class TestMimeTypesMapping:
    """Tests para verificar el mapeo de MIME types."""

    def test_mime_types_common_formats(self):
        """Verifica que los formatos comunes tienen MIME types correctos."""
        assert MIME_TYPES['.docx'] == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        assert MIME_TYPES['.pdf'] == 'application/pdf'
        assert MIME_TYPES['.xlsx'] == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        assert MIME_TYPES['.txt'] == 'text/plain'
        assert MIME_TYPES['.json'] == 'application/json'

    def test_mime_types_dictionary_not_empty(self):
        """Verifica que el diccionario de MIME types no está vacío."""
        assert len(MIME_TYPES) > 0

    def test_mime_types_keys_lowercase(self):
        """Verifica que todas las extensiones están en minúsculas."""
        for key in MIME_TYPES.keys():
            assert key == key.lower(), f"Extension {key} should be lowercase"

    def test_mime_types_keys_start_with_dot(self):
        """Verifica que todas las extensiones empiezan con punto."""
        for key in MIME_TYPES.keys():
            assert key.startswith('.'), f"Extension {key} should start with dot"
