"""
Herramienta custom para rellenar formularios Word con python-docx
"""
import os
import sys
from typing import Dict, List, Optional, Tuple

try:
    from docx import Document
    from docx.table import Table, _Cell
    from docx.text.paragraph import Paragraph
except ImportError:
    print("⚠️ python-docx no está instalado. Ejecuta: uv pip install python-docx")
    sys.exit(1)

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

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
    Rellena un formulario Word usando python-docx con precisión quirúrgica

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
