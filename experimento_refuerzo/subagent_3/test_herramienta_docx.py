"""
Script de prueba para herramienta custom con python-docx
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from experimento_refuerzo.subagent_3.herramienta_docx import (
    analizar_estructura_documento,
    rellenar_formulario_word
)
from google.adk.tools import ToolContext


class MockToolContext:
    """Mock del ToolContext para pruebas"""
    pass


async def main():
    document_path = os.path.join(os.path.dirname(__file__), "ANEXOS_ECO.docx")

    print("=" * 80)
    print("TEST: HERRAMIENTA CUSTOM CON PYTHON-DOCX (Subagent 3)")
    print("=" * 80)
    print(f"Documento: {document_path}\n")

    # Crear mock context
    tool_context = MockToolContext()

    # Paso 1: Analizar estructura
    print("📋 PASO 1: Analizando estructura del documento...\n")
    resultado_analisis = await analizar_estructura_documento(tool_context, document_path)
    print(resultado_analisis)
    print("\n" + "=" * 80 + "\n")

    # Paso 2: Rellenar formulario
    print("✏️ PASO 2: Rellenando formulario con datos de Valio...\n")
    resultado_rellenado = await rellenar_formulario_word(
        tool_context,
        document_path,
        razon_social="Sociedad Profesional Valio Limitada",
        rut="77.714.387-5",
        representante_legal="Rodrigo Quilodrán Lagos"
    )
    print(resultado_rellenado)
    print("\n" + "=" * 80)

    # Información de archivo generado
    output_path = document_path.replace('.docx', '_rellenado.docx')
    if os.path.exists(output_path):
        file_size = os.path.getsize(output_path)
        print(f"\n✅ Archivo generado correctamente:")
        print(f"   Ruta: {output_path}")
        print(f"   Tamaño: {file_size} bytes")
        print(f"\n📝 Abre el archivo y compara con:")
        print(f"   - Original: {document_path}")
        print(f"   - Correcto: {os.path.join(os.path.dirname(document_path), '../ANEXOS_ECO_rellenado_correcto.docx')}")
    else:
        print(f"\n❌ No se generó el archivo: {output_path}")

    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
