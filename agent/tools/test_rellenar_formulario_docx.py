"""
Tests para rellenar_formulario_docx - Enfoque Markdown-Semántico
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import tempfile
import json
import os
from docx import Document
from docx.table import Table

from agent.tools.rellenar_formulario_docx import (
    convertir_docx_a_markdown,
    aplicar_receta_edicion,
    _find_table_by_content,
    _find_row_in_table,
    _determine_target_column,
    _verify_no_redundancy
)


# =============================================================================
# FIXTURES
# =============================================================================

@pytest.fixture
def mock_tool_context():
    """Mock ToolContext para tests"""
    context = AsyncMock()
    context.save_artifact = AsyncMock(return_value=1)
    return context


@pytest.fixture
def sample_docx_with_table():
    """Crea un documento DOCX temporal con tabla para tests"""
    doc = Document()

    # Agregar párrafo inicial
    doc.add_paragraph("Formulario de Prueba")

    # Agregar tabla de datos del oferente
    table = doc.add_table(rows=3, cols=2)
    table.cell(0, 0).text = "Nombre del Oferente"
    table.cell(0, 1).text = ""  # Celda vacía
    table.cell(1, 0).text = "RUT"
    table.cell(1, 1).text = ""  # Celda vacía
    table.cell(2, 0).text = "Dirección"
    table.cell(2, 1).text = ""  # Celda vacía

    # Agregar tabla de firmas
    firma_table = doc.add_table(rows=2, cols=2)
    firma_table.cell(0, 0).text = ""  # Espacio para nombre
    firma_table.cell(0, 1).text = ""  # Espacio para nombre
    firma_table.cell(1, 0).text = "PERSONA NATURAL"
    firma_table.cell(1, 1).text = "REPRESENTANTE LEGAL"

    # Guardar en archivo temporal
    with tempfile.NamedTemporaryFile(mode='wb', suffix='.docx', delete=False) as f:
        doc.save(f.name)
        temp_path = f.name

    yield temp_path

    # Cleanup
    if os.path.exists(temp_path):
        os.remove(temp_path)

    # Cleanup documento rellenado si existe
    rellenado_path = temp_path.replace('.docx', '_rellenado.docx')
    if os.path.exists(rellenado_path):
        os.remove(rellenado_path)


# =============================================================================
# TESTS: convertir_docx_a_markdown
# =============================================================================

@pytest.mark.asyncio
async def test_convertir_docx_a_markdown_basic(mock_tool_context, sample_docx_with_table):
    """Test conversión básica DOCX → Markdown"""
    result = await convertir_docx_a_markdown(mock_tool_context, sample_docx_with_table)

    assert "✅ Conversión exitosa" in result
    assert "Nombre del Oferente" in result
    assert "RUT" in result
    assert "Tablas detectadas" in result


@pytest.mark.asyncio
async def test_convertir_docx_a_markdown_file_not_found(mock_tool_context):
    """Test manejo de archivo no encontrado"""
    result = await convertir_docx_a_markdown(mock_tool_context, "/nonexistent/file.docx")

    assert "❌" in result
    assert "no encontrado" in result.lower()


# =============================================================================
# TESTS: Funciones Helper
# =============================================================================

def test_find_table_by_content():
    """Test búsqueda de tabla por contenido"""
    doc = Document()

    # Tabla 1
    table1 = doc.add_table(rows=1, cols=1)
    table1.cell(0, 0).text = "Algún otro contenido"

    # Tabla 2 (objetivo)
    table2 = doc.add_table(rows=1, cols=1)
    table2.cell(0, 0).text = "Nombre del Oferente"

    # Buscar
    found = _find_table_by_content(doc, "contiene 'Nombre del Oferente'")

    assert found is not None
    # Verificar que es la tabla correcta por contenido
    assert "Nombre del Oferente" in found.cell(0, 0).text


def test_find_row_in_table():
    """Test búsqueda de fila en tabla"""
    doc = Document()
    table = doc.add_table(rows=3, cols=1)
    table.cell(0, 0).text = "Primera fila"
    table.cell(1, 0).text = "RUT"
    table.cell(2, 0).text = "Tercera fila"

    # Buscar fila con "RUT"
    row_idx = _find_row_in_table(table, "fila con 'RUT'")
    assert row_idx == 1


def test_find_row_in_table_arriba_de():
    """Test búsqueda de fila arriba de otra"""
    doc = Document()
    table = doc.add_table(rows=3, cols=1)
    table.cell(0, 0).text = "Espacio para nombre"
    table.cell(1, 0).text = "REPRESENTANTE LEGAL"
    table.cell(2, 0).text = "Otra fila"

    # Buscar fila arriba de "REPRESENTANTE LEGAL"
    row_idx = _find_row_in_table(table, "fila arriba de 'REPRESENTANTE LEGAL'")
    assert row_idx == 0


def test_determine_target_column():
    """Test determinación de columna objetivo"""
    doc = Document()
    table = doc.add_table(rows=1, cols=5)
    row = table.rows[0]

    # next
    assert _determine_target_column(row, 2, "next") == 3

    # same
    assert _determine_target_column(row, 2, "same") == 2

    # previous
    assert _determine_target_column(row, 2, "previous") == 1

    # número
    assert _determine_target_column(row, 2, "3") == 3


def test_verify_no_redundancy():
    """Test verificación de redundancias"""
    doc = Document()
    doc.add_paragraph("RUT: 77.714.387-5")
    doc.add_paragraph("Razón Social: Valio Limitada")

    field_values = {
        "RUT": "77.714.387-5",
        "Razón Social": "Valio Limitada"
    }

    verification = _verify_no_redundancy(doc, field_values)

    assert verification["RUT"] == 1
    assert verification["Razón Social"] == 1


def test_verify_redundancy_detected():
    """Test detección de redundancias"""
    doc = Document()
    doc.add_paragraph("RUT: 77.714.387-5")
    doc.add_paragraph("RUT duplicado: 77.714.387-5")

    field_values = {
        "RUT": "77.714.387-5"
    }

    verification = _verify_no_redundancy(doc, field_values)

    assert verification["RUT"] == 2  # Redundancia


# =============================================================================
# TESTS: aplicar_receta_edicion
# =============================================================================

@pytest.mark.asyncio
async def test_aplicar_receta_simple(mock_tool_context, sample_docx_with_table):
    """Test aplicación de receta con una sola edición"""
    receta = {
        "edits": [
            {
                "type": "fill_table_cell",
                "table_identifier": "contiene 'Nombre del Oferente'",
                "row_identifier": "fila con 'Nombre del Oferente'",
                "target_column": "next",
                "value": "Sociedad Profesional Valio Limitada",
                "field_name": "Razón Social"
            }
        ]
    }

    receta_json = json.dumps(receta)
    result = await aplicar_receta_edicion(mock_tool_context, sample_docx_with_table, receta_json)

    assert "✅ Receta de Edición Aplicada" in result
    assert "Razón Social" in result
    assert "Sociedad Profesional Valio Limitada" in result
    assert "VERIFICACIÓN EXITOSA" in result


@pytest.mark.asyncio
async def test_aplicar_receta_multiple_edits(mock_tool_context, sample_docx_with_table):
    """Test aplicación de múltiples ediciones"""
    receta = {
        "edits": [
            {
                "type": "fill_table_cell",
                "table_identifier": "contiene 'Nombre del Oferente'",
                "row_identifier": "fila con 'Nombre del Oferente'",
                "target_column": "next",
                "value": "Sociedad Profesional Valio Limitada",
                "field_name": "Razón Social"
            },
            {
                "type": "fill_table_cell",
                "table_identifier": "contiene 'RUT'",
                "row_identifier": "fila con 'RUT'",
                "target_column": "next",
                "value": "77.714.387-5",
                "field_name": "RUT"
            },
            {
                "type": "fill_table_cell",
                "table_identifier": "contiene 'REPRESENTANTE LEGAL'",
                "row_identifier": "fila arriba de 'REPRESENTANTE LEGAL'",
                "target_column": "same",
                "value": "Rodrigo Quilodrán Lagos",
                "field_name": "Representante Legal"
            }
        ]
    }

    receta_json = json.dumps(receta)
    result = await aplicar_receta_edicion(mock_tool_context, sample_docx_with_table, receta_json)

    assert "✅ Receta de Edición Aplicada" in result
    assert "Ediciones Aplicadas (3)" in result
    assert "Razón Social" in result
    assert "RUT" in result
    assert "Representante Legal" in result
    assert "VERIFICACIÓN EXITOSA" in result


@pytest.mark.asyncio
async def test_aplicar_receta_invalid_json(mock_tool_context, sample_docx_with_table):
    """Test manejo de JSON inválido"""
    result = await aplicar_receta_edicion(mock_tool_context, sample_docx_with_table, "{invalid json")

    assert "❌" in result
    assert "parsear json" in result.lower()


@pytest.mark.asyncio
async def test_aplicar_receta_table_not_found(mock_tool_context, sample_docx_with_table):
    """Test manejo de tabla no encontrada"""
    receta = {
        "edits": [
            {
                "type": "fill_table_cell",
                "table_identifier": "contiene 'Tabla Inexistente'",
                "row_identifier": "fila con 'algo'",
                "target_column": "next",
                "value": "Valor",
                "field_name": "Campo"
            }
        ]
    }

    receta_json = json.dumps(receta)
    result = await aplicar_receta_edicion(mock_tool_context, sample_docx_with_table, receta_json)

    assert "Tabla no encontrada" in result
    assert "Tabla Inexistente" in result


@pytest.mark.asyncio
async def test_aplicar_receta_row_not_found(mock_tool_context, sample_docx_with_table):
    """Test manejo de fila no encontrada"""
    receta = {
        "edits": [
            {
                "type": "fill_table_cell",
                "table_identifier": "contiene 'Nombre del Oferente'",
                "row_identifier": "fila con 'Fila Inexistente'",
                "target_column": "next",
                "value": "Valor",
                "field_name": "Campo"
            }
        ]
    }

    receta_json = json.dumps(receta)
    result = await aplicar_receta_edicion(mock_tool_context, sample_docx_with_table, receta_json)

    assert "Fila no encontrada" in result
    assert "Fila Inexistente" in result


@pytest.mark.asyncio
async def test_full_workflow_integration(mock_tool_context, sample_docx_with_table):
    """Test workflow completo: Markdown → Análisis → Receta → Fill → Verify"""

    # 1. Convertir a markdown
    markdown_result = await convertir_docx_a_markdown(mock_tool_context, sample_docx_with_table)
    assert "✅ Conversión exitosa" in markdown_result

    # 2. Generar receta (simulando análisis del agente)
    receta = {
        "edits": [
            {
                "type": "fill_table_cell",
                "table_identifier": "contiene 'Nombre del Oferente'",
                "row_identifier": "fila con 'Nombre del Oferente'",
                "target_column": "next",
                "value": "Sociedad Profesional Valio Limitada",
                "field_name": "Razón Social"
            },
            {
                "type": "fill_table_cell",
                "table_identifier": "contiene 'RUT'",
                "row_identifier": "fila con 'RUT'",
                "target_column": "next",
                "value": "77.714.387-5",
                "field_name": "RUT"
            }
        ]
    }

    # 3. Aplicar receta
    receta_json = json.dumps(receta)
    fill_result = await aplicar_receta_edicion(mock_tool_context, sample_docx_with_table, receta_json)

    assert "✅ Receta de Edición Aplicada" in fill_result
    assert "Ediciones Aplicadas (2)" in fill_result
    assert "VERIFICACIÓN EXITOSA" in fill_result

    # 4. Verificar que el documento rellenado existe y contiene los datos
    rellenado_path = sample_docx_with_table.replace('.docx', '_rellenado.docx')
    assert os.path.exists(rellenado_path)

    doc = Document(rellenado_path)
    texto_completo = "\n".join([p.text for p in doc.paragraphs])
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                texto_completo += "\n" + cell.text

    assert "Sociedad Profesional Valio Limitada" in texto_completo
    assert "77.714.387-5" in texto_completo

    # Verificar conteos
    assert texto_completo.count("Sociedad Profesional Valio Limitada") == 1
    assert texto_completo.count("77.714.387-5") == 1


# =============================================================================
# TESTS: Edge Cases
# =============================================================================

@pytest.mark.asyncio
async def test_preserve_formatting(mock_tool_context, sample_docx_with_table):
    """Test que el formato del documento se preserva"""
    # Contar párrafos y tablas antes
    doc_before = Document(sample_docx_with_table)
    num_paragraphs_before = len(doc_before.paragraphs)
    num_tables_before = len(doc_before.tables)

    # Aplicar receta
    receta = {
        "edits": [
            {
                "type": "fill_table_cell",
                "table_identifier": "contiene 'RUT'",
                "row_identifier": "fila con 'RUT'",
                "target_column": "next",
                "value": "77.714.387-5",
                "field_name": "RUT"
            }
        ]
    }

    await aplicar_receta_edicion(mock_tool_context, sample_docx_with_table, json.dumps(receta))

    # Verificar estructura preservada
    rellenado_path = sample_docx_with_table.replace('.docx', '_rellenado.docx')
    doc_after = Document(rellenado_path)

    assert len(doc_after.paragraphs) == num_paragraphs_before
    assert len(doc_after.tables) == num_tables_before


@pytest.mark.asyncio
async def test_cell_already_has_content(mock_tool_context):
    """Test manejo de celda que ya tiene contenido"""
    # Crear documento con celda pre-rellenada
    doc = Document()
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "RUT"
    table.cell(0, 1).text = "CONTENIDO PREVIO LARGO"

    with tempfile.NamedTemporaryFile(mode='wb', suffix='.docx', delete=False) as f:
        doc.save(f.name)
        temp_path = f.name

    try:
        receta = {
            "edits": [
                {
                    "type": "fill_table_cell",
                    "table_identifier": "contiene 'RUT'",
                    "row_identifier": "fila con 'RUT'",
                    "target_column": "next",
                    "value": "77.714.387-5",
                    "field_name": "RUT"
                }
            ]
        }

        result = await aplicar_receta_edicion(mock_tool_context, temp_path, json.dumps(receta))

        # Debe reportar warning
        assert "ya tiene contenido" in result.lower()

    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        rellenado_path = temp_path.replace('.docx', '_rellenado.docx')
        if os.path.exists(rellenado_path):
            os.remove(rellenado_path)
