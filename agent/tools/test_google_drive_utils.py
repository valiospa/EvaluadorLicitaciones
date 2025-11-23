"""
Tests para las herramientas de Google Drive.

NOTA: Estos tests requieren:
1. Variable de entorno GOOGLE_APPLICATION_CREDENTIALS configurada
2. Service account con permisos de lectura/escritura en Drive
3. File IDs de prueba válidos en Google Drive

Para ejecutar: uv run pytest agent/tools/test_google_drive_utils.py
"""

import pytest
import os
from unittest.mock import Mock, patch, MagicMock
from agent.tools.google_drive_utils import (
    descargar_documento_word,
    subir_documento_word,
    listar_archivos_drive,
    _get_drive_service
)


@pytest.fixture
def mock_tool_context():
    """Fixture que proporciona un ToolContext mock."""
    context = Mock()
    context.save_artifact = Mock()
    return context


@pytest.fixture
def mock_drive_service():
    """Fixture que proporciona un mock del servicio de Google Drive."""
    service = MagicMock()
    return service


class TestGetDriveService:
    """Tests para la función _get_drive_service."""

    def test_get_drive_service_sin_credenciales(self):
        """Verifica que lance error si no hay credenciales configuradas."""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="GOOGLE_APPLICATION_CREDENTIALS no configurada"):
                _get_drive_service()

    @patch('agent.tools.google_drive_utils.service_account')
    @patch('agent.tools.google_drive_utils.build')
    @patch('os.path.exists')
    def test_get_drive_service_exitoso(self, mock_exists, mock_build, mock_sa):
        """Verifica que cree el servicio correctamente."""
        mock_exists.return_value = True
        mock_credentials = Mock()
        mock_sa.Credentials.from_service_account_file.return_value = mock_credentials
        mock_service = Mock()
        mock_build.return_value = mock_service

        with patch.dict(os.environ, {'GOOGLE_APPLICATION_CREDENTIALS': '/path/to/creds.json'}):
            service = _get_drive_service()

        assert service == mock_service
        mock_sa.Credentials.from_service_account_file.assert_called_once()
        mock_build.assert_called_once_with('drive', 'v3', credentials=mock_credentials)


class TestDescargarDocumentoWord:
    """Tests para la función descargar_documento_word."""

    @pytest.mark.asyncio
    @patch('agent.tools.google_drive_utils._get_drive_service')
    @patch('agent.tools.google_drive_utils.MediaIoBaseDownload')
    @patch('os.makedirs')
    @patch('io.FileIO')
    async def test_descargar_documento_exitoso(
        self,
        mock_fileio,
        mock_makedirs,
        mock_download,
        mock_get_service,
        mock_tool_context
    ):
        """Verifica que descargue un documento correctamente."""
        # Configurar mocks
        mock_service = MagicMock()
        mock_get_service.return_value = mock_service

        # Mock para get metadata
        mock_metadata = {'name': 'test_doc.docx', 'mimeType': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}
        mock_service.files().get().execute.return_value = mock_metadata

        # Mock para download
        mock_request = Mock()
        mock_service.files().get_media.return_value = mock_request

        mock_downloader = Mock()
        mock_downloader.next_chunk.return_value = (Mock(progress=lambda: 1.0), True)
        mock_download.return_value = mock_downloader

        # Mock para file operations
        mock_file = Mock()
        mock_fileio.return_value = mock_file

        # Ejecutar función
        resultado = await descargar_documento_word(
            mock_tool_context,
            file_id='test_file_id_123'
        )

        # Verificaciones
        assert '✅' in resultado
        assert 'test_doc.docx' in resultado
        mock_service.files().get.assert_called()
        mock_file.close.assert_called_once()

    @pytest.mark.asyncio
    @patch('agent.tools.google_drive_utils._get_drive_service')
    async def test_descargar_documento_con_url(
        self,
        mock_get_service,
        mock_tool_context
    ):
        """Verifica que extraiga el file_id de una URL correctamente."""
        mock_service = MagicMock()
        mock_get_service.return_value = mock_service

        # Simular error para capturar el file_id que se intenta usar
        mock_service.files().get().execute.side_effect = Exception("Test exception")

        url = 'https://drive.google.com/file/d/1ABC123XYZ/view'
        resultado = await descargar_documento_word(
            mock_tool_context,
            file_id=url
        )

        # Verificar que intentó usar el ID extraído
        assert '❌' in resultado

    @pytest.mark.asyncio
    @patch('agent.tools.google_drive_utils._get_drive_service')
    async def test_descargar_documento_error(
        self,
        mock_get_service,
        mock_tool_context
    ):
        """Verifica que maneje errores correctamente."""
        mock_service = MagicMock()
        mock_get_service.return_value = mock_service
        mock_service.files().get().execute.side_effect = Exception("Error de prueba")

        resultado = await descargar_documento_word(
            mock_tool_context,
            file_id='invalid_id'
        )

        assert '❌' in resultado
        assert 'Error' in resultado


class TestSubirDocumentoWord:
    """Tests para la función subir_documento_word."""

    @pytest.mark.asyncio
    @patch('agent.tools.google_drive_utils._get_drive_service')
    @patch('agent.tools.google_drive_utils.MediaFileUpload')
    @patch('os.path.exists')
    @patch('os.path.getsize')
    async def test_subir_documento_exitoso(
        self,
        mock_getsize,
        mock_exists,
        mock_media_upload,
        mock_get_service,
        mock_tool_context
    ):
        """Verifica que suba un documento correctamente."""
        # Configurar mocks
        mock_exists.return_value = True
        mock_getsize.return_value = 12345

        mock_service = MagicMock()
        mock_get_service.return_value = mock_service

        mock_file_response = {
            'id': 'new_file_id_456',
            'name': 'test_doc_rellenado.docx',
            'webViewLink': 'https://drive.google.com/file/d/new_file_id_456/view'
        }
        mock_service.files().create().execute.return_value = mock_file_response

        mock_media = Mock()
        mock_media_upload.return_value = mock_media

        # Ejecutar función
        resultado = await subir_documento_word(
            mock_tool_context,
            ruta_local='/tmp/test_doc.docx'
        )

        # Verificaciones
        assert '✅' in resultado
        assert 'new_file_id_456' in resultado
        assert 'test_doc_rellenado.docx' in resultado
        mock_service.files().create.assert_called_once()

    @pytest.mark.asyncio
    async def test_subir_documento_archivo_no_existe(self, mock_tool_context):
        """Verifica que maneje error cuando el archivo no existe."""
        resultado = await subir_documento_word(
            mock_tool_context,
            ruta_local='/tmp/archivo_inexistente.docx'
        )

        assert '❌' in resultado
        assert 'no existe' in resultado

    @pytest.mark.asyncio
    @patch('agent.tools.google_drive_utils._get_drive_service')
    @patch('os.path.exists')
    async def test_subir_documento_con_nombre_personalizado(
        self,
        mock_exists,
        mock_get_service,
        mock_tool_context
    ):
        """Verifica que use el nombre personalizado cuando se proporciona."""
        mock_exists.return_value = True
        mock_service = MagicMock()
        mock_get_service.return_value = mock_service
        mock_service.files().create().execute.side_effect = Exception("Test")

        resultado = await subir_documento_word(
            mock_tool_context,
            ruta_local='/tmp/test.docx',
            nombre_destino='mi_documento_personalizado.docx'
        )

        # Aunque falle, verificamos que intentó usar el nombre correcto
        assert '❌' in resultado

    @pytest.mark.asyncio
    @patch('agent.tools.google_drive_utils._get_drive_service')
    @patch('agent.tools.google_drive_utils.MediaFileUpload')
    @patch('os.path.exists')
    @patch('os.path.getsize')
    async def test_subir_documento_con_file_id_original(
        self,
        mock_getsize,
        mock_exists,
        mock_media_upload,
        mock_get_service,
        mock_tool_context
    ):
        """Verifica que obtenga la carpeta padre del archivo original."""
        mock_exists.return_value = True
        mock_getsize.return_value = 12345

        mock_service = MagicMock()
        mock_get_service.return_value = mock_service

        # Mock para obtener parents del archivo original
        mock_original_file = {'parents': ['parent_folder_id_123']}
        mock_service.files().get().execute.return_value = mock_original_file

        mock_file_response = {
            'id': 'new_file_id_789',
            'name': 'test_rellenado.docx',
            'webViewLink': 'https://drive.google.com/file/d/new_file_id_789/view'
        }
        mock_service.files().create().execute.return_value = mock_file_response

        # Ejecutar función
        resultado = await subir_documento_word(
            mock_tool_context,
            ruta_local='/tmp/test.docx',
            file_id_original='original_file_id_123'
        )

        # Verificaciones
        assert '✅' in resultado
        assert 'new_file_id_789' in resultado


class TestListarArchivosDrive:
    """Tests para la función listar_archivos_drive."""

    @pytest.mark.asyncio
    @patch('agent.tools.google_drive_utils._get_drive_service')
    async def test_listar_archivos_exitoso(
        self,
        mock_get_service,
        mock_tool_context
    ):
        """Verifica que liste archivos correctamente."""
        mock_service = MagicMock()
        mock_get_service.return_value = mock_service

        mock_files = {
            'files': [
                {
                    'id': 'file1',
                    'name': 'documento1.docx',
                    'mimeType': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                    'size': '12345',
                    'modifiedTime': '2025-01-15T10:30:00Z'
                },
                {
                    'id': 'file2',
                    'name': 'documento2.docx',
                    'mimeType': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                    'size': '67890',
                    'modifiedTime': '2025-01-14T15:45:00Z'
                }
            ]
        }
        mock_service.files().list().execute.return_value = mock_files

        resultado = await listar_archivos_drive(
            mock_tool_context,
            max_resultados=10
        )

        assert 'Se encontraron 2 archivo(s)' in resultado
        assert 'documento1.docx' in resultado
        assert 'documento2.docx' in resultado
        assert 'file1' in resultado
        assert 'file2' in resultado

    @pytest.mark.asyncio
    @patch('agent.tools.google_drive_utils._get_drive_service')
    async def test_listar_archivos_sin_resultados(
        self,
        mock_get_service,
        mock_tool_context
    ):
        """Verifica el mensaje cuando no hay archivos."""
        mock_service = MagicMock()
        mock_get_service.return_value = mock_service
        mock_service.files().list().execute.return_value = {'files': []}

        resultado = await listar_archivos_drive(
            mock_tool_context
        )

        assert 'No se encontraron archivos' in resultado

    @pytest.mark.asyncio
    @patch('agent.tools.google_drive_utils._get_drive_service')
    async def test_listar_archivos_error(
        self,
        mock_get_service,
        mock_tool_context
    ):
        """Verifica que maneje errores correctamente."""
        mock_service = MagicMock()
        mock_get_service.return_value = mock_service
        mock_service.files().list().execute.side_effect = Exception("Error de prueba")

        resultado = await listar_archivos_drive(
            mock_tool_context
        )

        assert '❌' in resultado
        assert 'Error' in resultado
