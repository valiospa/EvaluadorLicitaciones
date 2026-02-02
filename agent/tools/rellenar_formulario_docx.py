"""
Herramienta custom para rellenar formularios Word con python-docx
"""
import os
import asyncio
import json
from typing import Dict, List, Optional, Tuple

try:
    from docx import Document
    from docx.table import Table, _Cell, _Row
    from docx.text.paragraph import Paragraph
except ImportError:
    raise ImportError("python-docx no está instalado. Ejecuta: uv pip install python-docx")

from google.adk.tools import ToolContext


def analizar_tabla(tabla: Table, tabla_idx: int) -> Dict:
    """
    Analiza la estructura de una tabla y retorna información detallada

    Args:
        tabla: Objeto tabla de python-docx
        tabla_idx: Índice de la tabla en el documento

    Returns:
        Dict con información de la tabla
    """
    info = {
        "index": tabla_idx,
        "rows": len(tabla.rows),
        "cols": len(tabla.columns) if tabla.rows else 0,
        "cells": []
    }

    for row_idx, row in enumerate(tabla.rows):
        for col_idx, cell in enumerate(row.cells):
            cell_text = cell.text.strip()
            if cell_text:  # Solo registrar celdas con contenido
                info["cells"].append({
                    "row": row_idx,
                    "col": col_idx,
                    "text": cell_text,
                    "text_preview": cell_text[:50]
                })

    return info


async def analizar_estructura_documento(
    tool_context: ToolContext,
    document_path: str
) -> str:
    """
    Analiza la estructura completa de un documento Word, enfocándose en tablas

    Args:
        tool_context: Contexto de herramienta ADK
        document_path: Ruta al documento Word

    Returns:
        Reporte detallado de la estructura del documento
    """
    try:
        doc = Document(document_path)

        reporte = ["# Análisis de Estructura del Documento\n"]
        reporte.append(f"**Documento**: {document_path}\n")
        reporte.append(f"**Párrafos**: {len(doc.paragraphs)}\n")
        reporte.append(f"**Tablas**: {len(doc.tables)}\n\n")

        # Analizar cada tabla
        for idx, tabla in enumerate(doc.tables):
            info = analizar_tabla(tabla, idx)
            reporte.append(f"## Tabla {idx}\n")
            reporte.append(f"- Filas: {info['rows']}\n")
            reporte.append(f"- Columnas: {info['cols']}\n")
            reporte.append(f"- Celdas con contenido: {len(info['cells'])}\n\n")

            # Mostrar primeras celdas
            reporte.append("### Contenido (primeras 10 celdas):\n")
            for cell_info in info['cells'][:10]:
                reporte.append(f"- [{cell_info['row']},{cell_info['col']}]: {cell_info['text_preview']}\n")

            reporte.append("\n")

        return "".join(reporte)

    except Exception as e:
        return f"❌ Error al analizar documento: {str(e)}"


def encontrar_celda_por_texto(tabla: Table, texto_buscar: str, exacto: bool = False) -> Optional[Tuple[int, int]]:
    """
    Encuentra una celda en una tabla que contenga cierto texto

    Args:
        tabla: Objeto tabla de python-docx
        texto_buscar: Texto a buscar en las celdas
        exacto: Si True, busca coincidencia exacta; si False, busca substring

    Returns:
        Tupla (row_idx, col_idx) de la celda encontrada, o None
    """
    for row_idx, row in enumerate(tabla.rows):
        for col_idx, cell in enumerate(row.cells):
            cell_text = cell.text.strip()
            if exacto:
                if cell_text == texto_buscar:
                    return (row_idx, col_idx)
            else:
                if texto_buscar.lower() in cell_text.lower():
                    return (row_idx, col_idx)
    return None


async def rellenar_formulario_word(
    tool_context: ToolContext,
    document_path: str,
    razon_social: str,
    rut: str,
    representante_legal: str
) -> str:
    """
    DEPRECATED: Usa el enfoque markdown-semántico en su lugar.

    Esta función usa lógica hardcoded para una estructura específica.
    Para formularios de estructura desconocida, usa:
    1. convertir_docx_a_markdown()
    2. aplicar_receta_edicion()

    Rellena un formulario Word usando python-docx con lógica hardcoded.

    Args:
        tool_context: Contexto de herramienta ADK
        document_path: Ruta al documento Word original
        razon_social: Razón social del oferente
        rut: RUT del oferente
        representante_legal: Nombre del representante legal

    Returns:
        Mensaje con resultado de la operación
    """
    try:
        # Cargar documento
        doc = Document(document_path)
        cambios_realizados = []

        print(f"📄 Documento cargado: {len(doc.tables)} tablas encontradas")

        # ESTRATEGIA: Identificar y rellenar cada tabla específica

        # 1. Buscar tabla con "Nombre del Oferente" y "RUT"
        for tabla_idx, tabla in enumerate(doc.tables):
            # Buscar celda con "Nombre del Oferente"
            pos_nombre = encontrar_celda_por_texto(tabla, "Nombre del Oferente")

            if pos_nombre:
                row_nombre, col_nombre = pos_nombre
                print(f"✅ Encontrada celda 'Nombre del Oferente' en tabla {tabla_idx} [{row_nombre},{col_nombre}]")

                # Verificar si es tabla de 2 columnas
                num_cols = len(tabla.columns)

                if num_cols >= 2:
                    # La celda de valor está en la misma fila, columna siguiente
                    celda_valor = tabla.rows[row_nombre].cells[col_nombre + 1]

                    # VERIFICACIÓN: Solo rellenar si la celda está vacía o casi vacía
                    texto_actual = celda_valor.text.strip()
                    if len(texto_actual) < 5:  # Celda vacía o con muy poco texto
                        celda_valor.text = razon_social
                        cambios_realizados.append(f"✅ Razón social insertada en tabla {tabla_idx} [{row_nombre},{col_nombre + 1}]")
                        print(f"   Razón social insertada: {razon_social}")
                    else:
                        print(f"   ⚠️ Celda ya tiene contenido: '{texto_actual}' - no se modifica")

                # Buscar celda con "RUT" en la MISMA tabla
                pos_rut = encontrar_celda_por_texto(tabla, "RUT")

                if pos_rut:
                    row_rut, col_rut = pos_rut
                    print(f"✅ Encontrada celda 'RUT' en tabla {tabla_idx} [{row_rut},{col_rut}]")

                    if num_cols >= 2:
                        celda_valor_rut = tabla.rows[row_rut].cells[col_rut + 1]

                        texto_actual_rut = celda_valor_rut.text.strip()
                        if len(texto_actual_rut) < 5:
                            celda_valor_rut.text = rut
                            cambios_realizados.append(f"✅ RUT insertado en tabla {tabla_idx} [{row_rut},{col_rut + 1}]")
                            print(f"   RUT insertado: {rut}")
                        else:
                            print(f"   ⚠️ Celda RUT ya tiene contenido: '{texto_actual_rut}' - no se modifica")

                # Ya procesamos esta tabla, salir del loop
                break

        # 2. Buscar tabla con "REPRESENTANTE LEGAL" (tabla de firmas)
        for tabla_idx, tabla in enumerate(doc.tables):
            pos_rep_legal = encontrar_celda_por_texto(tabla, "REPRESENTANTE LEGAL")

            if pos_rep_legal:
                row_rep, col_rep = pos_rep_legal
                print(f"✅ Encontrada celda 'REPRESENTANTE LEGAL' en tabla {tabla_idx} [{row_rep},{col_rep}]")

                # La celda del nombre del representante está ARRIBA de "NOMBRE - FIRMA"
                # Buscar si hay una fila anterior con celda vacía en la misma columna
                if row_rep > 0:
                    celda_firma = tabla.rows[row_rep - 1].cells[col_rep]
                    texto_firma = celda_firma.text.strip()

                    if len(texto_firma) < 5:  # Celda vacía o casi vacía
                        celda_firma.text = representante_legal
                        cambios_realizados.append(f"✅ Representante legal insertado en tabla {tabla_idx} [{row_rep - 1},{col_rep}]")
                        print(f"   Representante legal insertado: {representante_legal}")
                    else:
                        print(f"   ⚠️ Celda de firma ya tiene contenido: '{texto_firma}' - no se modifica")

                break

        # Guardar documento modificado
        output_path = document_path.replace('.docx', '_rellenado.docx')
        doc.save(output_path)
        print(f"💾 Documento guardado: {output_path}")

        # VERIFICACIÓN: Leer documento de vuelta y contar apariciones
        doc_verificacion = Document(output_path)
        texto_completo = "\n".join([para.text for para in doc_verificacion.paragraphs])
        for tabla in doc_verificacion.tables:
            for row in tabla.rows:
                for cell in row.cells:
                    texto_completo += "\n" + cell.text

        # Contar apariciones
        apariciones_rut = texto_completo.count(rut)
        apariciones_razon = texto_completo.count(razon_social)
        apariciones_rep = texto_completo.count(representante_legal)

        verificacion = f"""
**Verificación de apariciones**:
- RUT "{rut}": {apariciones_rut} vez/veces
- Razón social "{razon_social}": {apariciones_razon} vez/veces
- Representante legal "{representante_legal}": {apariciones_rep} vez/veces
"""

        # Verificar campo "VALOR TOTAL BRUTO"
        if "VALOR TOTAL BRUTO" in texto_completo:
            verificacion += "- ✅ 'VALOR TOTAL BRUTO' preservado correctamente\n"
        else:
            verificacion += "- ⚠️ 'VALOR TOTAL BRUTO' no encontrado (¿fue modificado?)\n"

        # Resultado final
        resultado = f"""
✅ Formulario rellenado con herramientas custom (python-docx)

**Documento generado**: {output_path}

**Cambios realizados**:
{chr(10).join(cambios_realizados)}

{verificacion}

**Análisis**:
- RUT debe aparecer EXACTAMENTE 1 vez → {"✅ CORRECTO" if apariciones_rut == 1 else f"⚠️ PROBLEMA: aparece {apariciones_rut} veces"}

**Proceso**:
1. Análisis de estructura de tablas con python-docx
2. Identificación de celdas específicas por contenido
3. Inserción precisa en celda adyacente (columna siguiente)
4. Verificación de redundancias

Archivo listo para descarga.
"""

        return resultado

    except Exception as e:
        import traceback
        return f"❌ Error al rellenar documento: {str(e)}\n\nTraceback:\n{traceback.format_exc()}"


# =============================================================================
# NUEVO ENFOQUE: Markdown-Semántico
# =============================================================================

async def convertir_docx_a_markdown(
    tool_context: ToolContext,
    document_path: str
) -> str:
    """
    Convierte DOCX a Markdown usando Pandoc.

    Args:
        tool_context: Contexto de herramienta ADK
        document_path: Ruta al documento Word

    Returns:
        String de markdown con tablas preservadas
    """
    try:
        # Verificar que el archivo existe
        if not os.path.exists(document_path):
            return f"❌ Error: Archivo no encontrado: {document_path}"

        # Ejecutar pandoc con asyncio subprocess
        process = await asyncio.create_subprocess_exec(
            'pandoc',
            '-f', 'docx',
            '-t', 'markdown',
            '--wrap=none',
            document_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        stdout, stderr = await process.communicate()

        if process.returncode != 0:
            error_msg = stderr.decode('utf-8', errors='replace')
            return f"❌ Error de Pandoc: {error_msg}"

        markdown = stdout.decode('utf-8', errors='replace')

        # Validación básica
        if len(markdown) < 100:
            return f"⚠️ Advertencia: Conversión parece incompleta (solo {len(markdown)} caracteres)"

        # Contar tablas (aproximado)
        tabla_count = markdown.count('|') // 4  # Heurística: aprox 4 pipes por tabla

        return f"""✅ Conversión exitosa

**Documento**: {os.path.basename(document_path)}
**Caracteres**: {len(markdown)}
**Tablas detectadas**: ~{tabla_count}

---

{markdown}
"""

    except FileNotFoundError:
        return "❌ Error: Pandoc no está instalado. Ejecuta: brew install pandoc"
    except Exception as e:
        import traceback
        return f"❌ Error al convertir documento: {str(e)}\n\nTraceback:\n{traceback.format_exc()}"


def _find_table_by_content(doc: Document, identifier: str) -> Optional[Table]:
    """
    Encuentra tabla que contiene el texto identificador.

    Args:
        doc: Documento python-docx
        identifier: Texto a buscar (ej: "contiene 'Nombre del Oferente'")

    Returns:
        Tabla encontrada o None
    """
    # Extraer texto de búsqueda del identificador
    # Formato esperado: "contiene 'Texto a buscar'"
    if "contiene" in identifier.lower():
        # Extraer texto entre comillas
        import re
        match = re.search(r"'([^']+)'", identifier)
        if not match:
            return None
        search_text = match.group(1)
    else:
        search_text = identifier

    # Buscar tabla que contenga el texto
    for tabla in doc.tables:
        for row in tabla.rows:
            for cell in row.cells:
                if search_text.lower() in cell.text.lower():
                    return tabla
    return None


def _find_row_in_table(table: Table, identifier: str) -> Optional[int]:
    """
    Encuentra índice de fila que contiene el texto identificador.

    Args:
        table: Tabla python-docx
        identifier: Texto a buscar (ej: "fila con 'RUT'")

    Returns:
        Índice de fila o None

    Casos especiales:
    - "fila arriba de X": Busca fila con X, retorna índice - 1
    - "fila debajo de X": Busca fila con X, retorna índice + 1
    """
    import re

    # Casos especiales
    if "arriba de" in identifier.lower():
        match = re.search(r"'([^']+)'", identifier)
        if not match:
            return None
        search_text = match.group(1)

        for row_idx, row in enumerate(table.rows):
            for cell in row.cells:
                if search_text.lower() in cell.text.lower():
                    if row_idx > 0:
                        return row_idx - 1
        return None

    elif "debajo de" in identifier.lower():
        match = re.search(r"'([^']+)'", identifier)
        if not match:
            return None
        search_text = match.group(1)

        for row_idx, row in enumerate(table.rows):
            for cell in row.cells:
                if search_text.lower() in cell.text.lower():
                    if row_idx < len(table.rows) - 1:
                        return row_idx + 1
        return None

    # Caso normal: "fila con X"
    if "fila con" in identifier.lower():
        match = re.search(r"'([^']+)'", identifier)
        if not match:
            return None
        search_text = match.group(1)
    else:
        search_text = identifier

    for row_idx, row in enumerate(table.rows):
        for cell in row.cells:
            if search_text.lower() in cell.text.lower():
                return row_idx

    return None


def _determine_target_column(row: _Row, identifier_col: int, target_spec: str) -> int:
    """
    Determina índice de columna objetivo.

    Args:
        row: Fila de la tabla
        identifier_col: Columna donde se encontró el identificador
        target_spec: "next", "same", "previous", o número

    Returns:
        Índice de columna objetivo
    """
    if target_spec == "next":
        return identifier_col + 1
    elif target_spec == "same":
        return identifier_col
    elif target_spec == "previous":
        return identifier_col - 1 if identifier_col > 0 else 0
    else:
        # Asumir número
        try:
            return int(target_spec)
        except ValueError:
            return identifier_col + 1  # Default: next


def _verify_no_redundancy(doc: Document, field_values: Dict[str, str]) -> Dict[str, int]:
    """
    CRÍTICO: Verifica que cada valor insertado aparece exactamente 1 vez.

    Args:
        doc: Documento rellenado
        field_values: Dict de {field_name: value}

    Returns:
        Dict de {field_name: count}

    Raise warning si count != 1 para cualquier campo
    """
    # Extraer todo el texto del documento
    texto_completo = "\n".join([para.text for para in doc.paragraphs])
    for tabla in doc.tables:
        for row in tabla.rows:
            for cell in row.cells:
                texto_completo += "\n" + cell.text

    # Contar apariciones
    counts = {}
    for field_name, value in field_values.items():
        counts[field_name] = texto_completo.count(value)

    return counts


async def aplicar_receta_edicion(
    tool_context: ToolContext,
    document_path: str,
    receta_json: str
) -> str:
    """
    Aplica receta de edición al documento DOCX ORIGINAL usando navegación estructural.

    CRÍTICO: Modifica el DOCX original preservando TODO el formato. NO re-genera.

    Formato de Receta JSON (basado en ESTRUCTURA, no en texto exacto):
    {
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

    Args:
        tool_context: Contexto de herramienta ADK
        document_path: Ruta al documento ORIGINAL
        receta_json: JSON de receta como string

    Returns:
        Reporte detallado de ediciones aplicadas
    """
    try:
        # Parsear receta
        try:
            receta = json.loads(receta_json)
        except json.JSONDecodeError as e:
            return f"❌ Error al parsear JSON de receta: {str(e)}"

        if "edits" not in receta:
            return "❌ Error: Receta debe contener campo 'edits'"

        # Abrir documento
        doc = Document(document_path)
        ediciones_aplicadas = []
        warnings = []
        field_values = {}  # Para verificación

        # Aplicar cada edición
        for edit_idx, edit in enumerate(receta["edits"]):
            edit_num = edit_idx + 1

            # Validar campos requeridos
            required = ["type", "table_identifier", "row_identifier", "target_column", "value", "field_name"]
            missing = [f for f in required if f not in edit]
            if missing:
                warnings.append(f"⚠️ Edit {edit_num}: Faltan campos requeridos: {missing}")
                continue

            # Solo soportamos fill_table_cell por ahora
            if edit["type"] != "fill_table_cell":
                warnings.append(f"⚠️ Edit {edit_num}: Tipo '{edit['type']}' no soportado")
                continue

            # Extraer parámetros
            table_id = edit["table_identifier"]
            row_id = edit["row_identifier"]
            target_col_spec = edit["target_column"]
            value = edit["value"]
            field_name = edit["field_name"]

            # Registrar para verificación
            field_values[field_name] = value

            # 1. Encontrar tabla
            tabla = _find_table_by_content(doc, table_id)
            if tabla is None:
                warnings.append(f"❌ Edit {edit_num}: Tabla no encontrada con '{table_id}'")
                warnings.append(f"   Tablas disponibles: {len(doc.tables)}")
                continue

            # 2. Encontrar fila en tabla
            row_idx = _find_row_in_table(tabla, row_id)
            if row_idx is None:
                warnings.append(f"❌ Edit {edit_num}: Fila no encontrada con '{row_id}'")
                warnings.append(f"   Filas en tabla: {len(tabla.rows)}")
                continue

            # 3. Determinar columna donde se encontró el identificador
            # (necesario para target_column "next"/"previous")
            import re
            if "fila con" in row_id.lower() or "arriba de" in row_id.lower() or "debajo de" in row_id.lower():
                match = re.search(r"'([^']+)'", row_id)
                if match:
                    search_text = match.group(1)
                else:
                    search_text = row_id
            else:
                search_text = row_id

            identifier_col = 0  # Default
            row = tabla.rows[row_idx]
            for col_idx, cell in enumerate(row.cells):
                if search_text.lower() in cell.text.lower():
                    identifier_col = col_idx
                    break

            # 4. Determinar columna objetivo
            col_idx = _determine_target_column(row, identifier_col, target_col_spec)

            # Verificar que columna está en rango
            if col_idx >= len(row.cells):
                warnings.append(f"❌ Edit {edit_num}: Columna {col_idx} fuera de rango (tabla tiene {len(row.cells)} columnas)")
                continue

            # 5. Obtener celda objetivo
            celda = row.cells[col_idx]

            # Verificar si celda ya tiene contenido
            current_content = celda.text.strip()
            if len(current_content) > 5:
                warnings.append(f"⚠️ Edit {edit_num}: Celda ya tiene contenido: '{current_content[:50]}'")
                # Continuar de todas formas (reemplazar)

            # 6. Insertar valor
            celda.text = value
            ediciones_aplicadas.append({
                "edit_num": edit_num,
                "field_name": field_name,
                "value": value,
                "location": f"Tabla, Fila {row_idx}, Columna {col_idx}",
                "previous_content": current_content if current_content else "[vacío]"
            })

        # Guardar documento con sufijo
        output_path = document_path.replace('.docx', '_rellenado.docx')
        doc.save(output_path)

        # Verificación de redundancias
        doc_verificacion = Document(output_path)
        verification = _verify_no_redundancy(doc_verificacion, field_values)

        # Construir reporte
        reporte = ["✅ Receta de Edición Aplicada\n"]
        reporte.append(f"**Documento original**: {os.path.basename(document_path)}\n")
        reporte.append(f"**Documento rellenado**: {os.path.basename(output_path)}\n\n")

        reporte.append(f"## Ediciones Aplicadas ({len(ediciones_aplicadas)})\n\n")
        for edit in ediciones_aplicadas:
            reporte.append(f"**{edit['edit_num']}. {edit['field_name']}**\n")
            reporte.append(f"- Valor: `{edit['value']}`\n")
            reporte.append(f"- Ubicación: {edit['location']}\n")
            reporte.append(f"- Contenido previo: {edit['previous_content']}\n\n")

        if warnings:
            reporte.append(f"## ⚠️ Advertencias ({len(warnings)})\n\n")
            for warning in warnings:
                reporte.append(f"- {warning}\n")
            reporte.append("\n")

        reporte.append("## Verificación de Redundancias\n\n")
        all_ok = True
        for field_name, count in verification.items():
            status = "✅" if count == 1 else "❌"
            reporte.append(f"- {status} **{field_name}**: aparece {count} vez/veces (debe ser 1)\n")
            if count != 1:
                all_ok = False

        if all_ok:
            reporte.append("\n✅ **VERIFICACIÓN EXITOSA**: Todos los campos aparecen exactamente 1 vez\n")
        else:
            reporte.append("\n❌ **REDUNDANCIA DETECTADA**: Algunos campos aparecen más/menos de 1 vez\n")

        reporte.append(f"\n**Documento listo**: {output_path}\n")

        return "".join(reporte)

    except Exception as e:
        import traceback
        return f"❌ Error al aplicar receta: {str(e)}\n\nTraceback:\n{traceback.format_exc()}"
