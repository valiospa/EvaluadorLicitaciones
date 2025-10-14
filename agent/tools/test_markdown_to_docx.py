import asyncio
import os
import sys
import tempfile
import time
from unittest.mock import AsyncMock, MagicMock, patch, mock_open
import pytest

# Ensure current directory is in sys.path
sys.path.insert(0, os.path.dirname(__file__))

# Mock the google.adk modules since they might not be available in test environment
sys.modules['google.adk.tools.tool_context'] = MagicMock()
sys.modules['google.adk.tools.base_tool'] = MagicMock()
sys.modules['google.genai'] = MagicMock()
sys.modules['google.genai.types'] = MagicMock()

# Import the module after mocking dependencies
from markdown_to_docx import batch_render_to_docx


class MockToolContext:
    """Mock ToolContext for testing."""
    
    def __init__(self):
        self.artifacts = {}
        self.version_counter = 1
    
    async def save_artifact(self, filename, artifact):
        """Mock save_artifact method."""
        version = self.version_counter
        self.artifacts[filename] = {'artifact': artifact, 'version': version}
        self.version_counter += 1
        return version


class MockPart:
    """Mock types.Part for testing."""
    
    def __init__(self, data, mime_type):
        self.data = data
        self.mime_type = mime_type
    
    @classmethod
    def from_bytes(cls, data, mime_type):
        return cls(data, mime_type)


@pytest.fixture
def mock_tool_context():
    """Fixture providing a mock tool context."""
    return MockToolContext()


@pytest.fixture
def sample_documents():
    """Fixture providing sample markdown documents for testing."""
    return [
        {
            "title": "Documento Técnico",
            "content": "# Especificaciones Técnicas\n\n## Requisitos\n\n- Requisito 1\n- Requisito 2\n\n### Detalles\n\nContenido detallado del documento técnico."
        },
        {
            "title": "Propuesta Económica",
            "content": "# Propuesta Económica\n\n## Costos\n\n| Item | Precio |\n|------|--------|\n| Servicio A | $1000 |\n| Servicio B | $2000 |\n\n**Total:** $3000"
        },
        {
            "title": "Manual de Usuario",
            "content": "# Manual de Usuario\n\n## Introducción\n\nEste es el manual de usuario.\n\n## Instrucciones\n\n1. Paso uno\n2. Paso dos\n3. Paso tres\n\n> **Nota:** Importante seguir todos los pasos."
        }
    ]


@pytest.fixture
def single_document():
    """Fixture providing a single document for testing."""
    return [
        {
            "title": "Documento Simple",
            "content": "# Título Simple\n\nContenido básico en markdown."
        }
    ]


class TestBatchRenderToDocx:
    """Test suite for batch_render_to_docx function."""

    @pytest.mark.asyncio
    async def test_empty_documents_list_returns_error_message(self, mock_tool_context):
        """Test that empty documents list returns error message string."""
        result = await batch_render_to_docx(mock_tool_context, [])
        assert result == "La lista de documentos no puede estar vacía"

    @pytest.mark.asyncio
    async def test_invalid_document_structure_returns_error_message(self, mock_tool_context):
        """Test that invalid document structure returns error message string."""
        invalid_docs = [
            {"title": "Valid Doc", "content": "# Content"},
            {"title": "Invalid Doc"}  # Missing 'content' key
        ]
        result = await batch_render_to_docx(mock_tool_context, invalid_docs)
        assert result == "Documento 2 debe contener 'title' y 'content'"

    @pytest.mark.asyncio
    async def test_invalid_data_types_returns_error_message(self, mock_tool_context):
        """Test that invalid data types return error message string."""
        invalid_docs = [
            {"title": 123, "content": "# Content"}  # title should be string
        ]
        result = await batch_render_to_docx(mock_tool_context, invalid_docs)
        assert result == "Documento 1: 'title' y 'content' deben ser strings"

    @pytest.mark.asyncio
    @patch('markdown_to_docx.types.Part', MockPart)
    @patch('markdown_to_docx.asyncio.create_subprocess_exec')
    async def test_single_document_conversion_success(self, mock_subprocess, mock_tool_context, single_document):
        """Test successful conversion of a single document."""
        # Mock successful pandoc process
        mock_process = AsyncMock()
        mock_process.returncode = 0
        mock_process.communicate.return_value = (b"", b"")
        mock_subprocess.return_value = mock_process
        
        # Mock file operations
        mock_docx_content = b"fake docx content"
        
        with patch('builtins.open', mock_open(read_data=mock_docx_content)) as mock_file:
            result = await batch_render_to_docx(mock_tool_context, single_document)
            
            # Verify the result message
            assert "## Archivos DOCX Generados en Lote" in result
            assert "Se han generado exitosamente 1 formularios" in result
            assert "Documento Simple" in result
            assert "Documento Simple.docx" in result
            
            # Verify artifact was saved
            assert "Documento Simple.docx" in mock_tool_context.artifacts
            assert mock_tool_context.artifacts["Documento Simple.docx"]["version"] == 1

    @pytest.mark.asyncio
    @patch('markdown_to_docx.types.Part', MockPart)
    @patch('markdown_to_docx.asyncio.create_subprocess_exec')
    async def test_multiple_documents_conversion_success(self, mock_subprocess, mock_tool_context, sample_documents):
        """Test successful conversion of multiple documents."""
        # Mock successful pandoc process
        mock_process = AsyncMock()
        mock_process.returncode = 0
        mock_process.communicate.return_value = (b"", b"")
        mock_subprocess.return_value = mock_process
        
        # Mock file operations
        mock_docx_content = b"fake docx content"
        
        with patch('builtins.open', mock_open(read_data=mock_docx_content)) as mock_file:
            result = await batch_render_to_docx(mock_tool_context, sample_documents)
            
            # Verify the result message
            assert "## Archivos DOCX Generados en Lote" in result
            assert "Se han generado exitosamente 3 formularios" in result
            assert "Documento Técnico" in result
            assert "Propuesta Económica" in result
            assert "Manual de Usuario" in result
            
            # Verify all artifacts were saved
            expected_files = ["Documento Técnico.docx", "Propuesta Económica.docx", "Manual de Usuario.docx"]
            for filename in expected_files:
                assert filename in mock_tool_context.artifacts
            
            # Verify version numbers are assigned
            assert len(mock_tool_context.artifacts) == 3

    @pytest.mark.asyncio
    @patch('markdown_to_docx.types.Part', MockPart)
    @patch('markdown_to_docx.asyncio.create_subprocess_exec')
    async def test_parallel_execution_timing(self, mock_subprocess, mock_tool_context, sample_documents):
        """Test that multiple documents are processed in parallel, not sequentially."""
        # Mock pandoc process with artificial delay to test parallelism
        async def mock_pandoc_with_delay(*args, **kwargs):
            mock_process = AsyncMock()
            mock_process.returncode = 0
            mock_process.communicate = AsyncMock()
            
            async def delayed_communicate():
                await asyncio.sleep(0.1)  # 100ms delay per document
                return (b"", b"")
            
            mock_process.communicate = delayed_communicate
            return mock_process
        
        mock_subprocess.side_effect = mock_pandoc_with_delay
        
        # Mock file operations
        mock_docx_content = b"fake docx content"
        
        with patch('builtins.open', mock_open(read_data=mock_docx_content)):
            start_time = time.time()
            await batch_render_to_docx(mock_tool_context, sample_documents)
            end_time = time.time()
            
            execution_time = end_time - start_time
            
            # If executed sequentially, it would take ~300ms (3 * 100ms)
            # If executed in parallel, it should take ~100ms + overhead
            # We allow some overhead but it should be significantly less than sequential
            assert execution_time < 0.25, f"Execution took {execution_time:.3f}s, expected < 0.25s for parallel execution"
            
            # Verify all documents were processed
            assert len(mock_tool_context.artifacts) == 3

    @pytest.mark.asyncio
    @patch('markdown_to_docx.asyncio.create_subprocess_exec')
    async def test_pandoc_conversion_failure_returns_error_message(self, mock_subprocess, mock_tool_context, single_document):
        """Test handling of pandoc conversion failure returns error message string."""
        # Mock failed pandoc process
        mock_process = AsyncMock()
        mock_process.returncode = 1
        mock_process.communicate.return_value = (b"", b"pandoc: error message")
        mock_subprocess.return_value = mock_process
        result = await batch_render_to_docx(mock_tool_context, single_document)
        assert isinstance(result, str)
        assert result.startswith("Artifact saving failed:")

    @pytest.mark.asyncio
    @patch('markdown_to_docx.types.Part', MockPart)
    @patch('markdown_to_docx.asyncio.create_subprocess_exec')
    async def test_special_characters_in_title(self, mock_subprocess, mock_tool_context):
        """Test handling of special characters in document titles."""
        special_docs = [
            {
                "title": "Documento/Con Caracteres Especiales & Símbolos",
                "content": "# Contenido\n\nTexto con caracteres especiales."
            }
        ]
        
        # Mock successful pandoc process
        mock_process = AsyncMock()
        mock_process.returncode = 0
        mock_process.communicate.return_value = (b"", b"")
        mock_subprocess.return_value = mock_process
        
        mock_docx_content = b"fake docx content"
        
        with patch('builtins.open', mock_open(read_data=mock_docx_content)):
            result = await batch_render_to_docx(mock_tool_context, special_docs)
            
            # Verify filename sanitization
            expected_filename = "Documento_Con Caracteres Especiales & Símbolos.docx"
            assert expected_filename in mock_tool_context.artifacts

    @pytest.mark.asyncio
    @patch('markdown_to_docx.types.Part', MockPart)
    @patch('markdown_to_docx.asyncio.create_subprocess_exec')
    async def test_content_agnostic_conversion(self, mock_subprocess, mock_tool_context):
        """Test that the tool is truly content-agnostic and handles various markdown formats."""
        diverse_content_docs = [
            {
                "title": "Markdown Complejo",
                "content": """# Título Principal
                
## Subtítulo

### Lista con checkboxes
- [x] Tarea completada
- [ ] Tarea pendiente

### Código
```python
def hello_world():
    print("Hello, World!")
```

### Tabla
| Columna 1 | Columna 2 | Columna 3 |
|-----------|-----------|-----------|
| Dato 1    | Dato 2    | Dato 3    |

### Enlaces y imágenes
[Enlace](https://example.com)
![Imagen](image.png)

### Citas
> Esta es una cita importante
> que abarca múltiples líneas

### Texto con formato
**Negrita**, *cursiva*, ~~tachado~~

### Fórmulas matemáticas (si se soportan)
$$E = mc^2$$

### HTML embebido
<div class="custom">Contenido HTML</div>
"""
            },
            {
                "title": "Markdown Mínimo",
                "content": "Solo texto plano sin formato especial."
            },
            {
                "title": "Markdown Vacío",
                "content": ""
            }
        ]
        
        # Mock successful pandoc process
        mock_process = AsyncMock()
        mock_process.returncode = 0
        mock_process.communicate.return_value = (b"", b"")
        mock_subprocess.return_value = mock_process
        
        mock_docx_content = b"fake docx content"
        
        with patch('builtins.open', mock_open(read_data=mock_docx_content)):
            result = await batch_render_to_docx(mock_tool_context, diverse_content_docs)
            
            # Verify all documents were processed regardless of content complexity
            assert "Se han generado exitosamente 3 formularios" in result
            assert len(mock_tool_context.artifacts) == 3
            
            # Verify each document type was handled
            expected_files = ["Markdown Complejo.docx", "Markdown Mínimo.docx", "Markdown Vacío.docx"]
            for filename in expected_files:
                assert filename in mock_tool_context.artifacts

    @pytest.mark.asyncio
    @patch('markdown_to_docx.types.Part', MockPart)
    @patch('markdown_to_docx.asyncio.create_subprocess_exec')
    async def test_artifact_saving_failure_handling_returns_error_message(self, mock_subprocess, mock_tool_context, single_document):
        """Test handling of artifact saving failures returns error message string."""
        # Mock successful pandoc process
        mock_process = AsyncMock()
        mock_process.returncode = 0
        mock_process.communicate.return_value = (b"", b"")
        mock_subprocess.return_value = mock_process
        
        # Mock tool_context.save_artifact to raise an exception
        mock_tool_context.save_artifact = AsyncMock(side_effect=Exception("Artifact saving failed"))
        
        mock_docx_content = b"fake docx content"
        
        with patch('builtins.open', mock_open(read_data=mock_docx_content)):
            result = await batch_render_to_docx(mock_tool_context, single_document)
            assert isinstance(result, str)
            assert result.startswith("Artifact saving failed:")

    @pytest.mark.asyncio
    @patch('markdown_to_docx.types.Part', MockPart)
    @patch('markdown_to_docx.asyncio.create_subprocess_exec')
    async def test_large_batch_processing(self, mock_subprocess, mock_tool_context):
        """Test processing of a large batch of documents."""
        # Create a large batch of documents
        large_batch = []
        for i in range(10):
            large_batch.append({
                "title": f"Documento {i+1:02d}",
                "content": f"# Documento {i+1}\n\nContenido del documento número {i+1}.\n\n## Sección\n\nMás contenido aquí."
            })
        
        # Mock successful pandoc process
        mock_process = AsyncMock()
        mock_process.returncode = 0
        mock_process.communicate.return_value = (b"", b"")
        mock_subprocess.return_value = mock_process
        
        mock_docx_content = b"fake docx content"
        
        with patch('builtins.open', mock_open(read_data=mock_docx_content)):
            result = await batch_render_to_docx(mock_tool_context, large_batch)
            
            # Verify all documents were processed
            assert "Se han generado exitosamente 10 formularios" in result
            assert len(mock_tool_context.artifacts) == 10
            
            # Verify all expected files are present
            for i in range(10):
                expected_filename = f"Documento {i+1:02d}.docx"
                assert expected_filename in mock_tool_context.artifacts
