"""
Herramienta para rellenar formularios usando pandoc
"""
import subprocess
import re
import os
import sys
from typing import Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from google.adk.tools import ToolContext


async def rellenar_formulario_con_pandoc(
    tool_context: ToolContext,
    document_path: str,
    razon_social: str,
    rut: str,
    representante_legal: str
) -> str:
    """
    Rellena un formulario Word usando pandoc: Word → Markdown → modificar → Word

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
        # Rutas de archivos
        dir_path = os.path.dirname(document_path)
        base_name = os.path.basename(document_path).replace('.docx', '')
        md_path = os.path.join(dir_path, f"{base_name}_temp.md")
        output_path = os.path.join(dir_path, f"{base_name}_rellenado.docx")

        # Paso 1: Convertir Word → Markdown
        print(f"📝 Convirtiendo {document_path} a Markdown...")
        subprocess.run([
            "pandoc",
            document_path,
            "-t", "markdown",
            "-o", md_path
        ], check=True, capture_output=True)

        # Paso 2: Leer Markdown
        with open(md_path, 'r', encoding='utf-8') as f:
            md_content = f.read()

        print("📄 Markdown original:")
        print(md_content[:500])

        # Paso 3: Modificar Markdown con precisión

        # 3.1: Rellenar "Nombre del Oferente" (tabla simple)
        # Patrón: busca la fila completa con "Nombre del Oferente" y la celda vacía siguiente
        pattern_nombre = r'(\*\*Nombre del\s+\n\s+Oferente\*\*\s+)()'
        replacement_nombre = f'\\1{razon_social}\n'

        md_modified = re.sub(pattern_nombre, replacement_nombre, md_content)

        # 3.2: Rellenar "RUT" (tabla simple)
        # Patrón: busca la fila con "RUT" y la celda vacía
        pattern_rut = r'(\*\*RUT\*\*\s+)()'
        replacement_rut = f'\\1{rut}'

        md_modified = re.sub(pattern_rut, replacement_rut, md_modified)

        # 3.3: Rellenar "REPRESENTANTE LEGAL" (tabla de firmas grid)
        # Buscar la celda vacía antes de la fila con "NOMBRE - FIRMA" y "REPRESENTANTE LEGAL"
        # Este es más complicado porque necesitamos insertar en la celda correcta

        # Buscar la tabla de firmas y agregar el nombre en la primera celda vacía
        pattern_firma = r'(\+:-+:\+:-+:\+\s*\n\|\s+)(\s+\|)'
        replacement_firma = f'\\1{representante_legal}\\2'

        md_modified = re.sub(pattern_firma, replacement_firma, md_modified)

        print("\n📄 Markdown modificado:")
        print(md_modified[:500])

        # Paso 4: Guardar Markdown modificado
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(md_modified)

        # Paso 5: Convertir Markdown → Word con template de referencia
        print(f"\n🔄 Convirtiendo Markdown de vuelta a Word...")
        subprocess.run([
            "pandoc",
            md_path,
            "-f", "markdown",
            "-o", output_path,
            "--reference-doc", document_path
        ], check=True, capture_output=True)

        print(f"✅ Documento generado: {output_path}")

        # Paso 6: Verificación básica
        # Verificar que el archivo fue creado
        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path)
            print(f"✅ Archivo creado correctamente: {file_size} bytes")

            # Limpiar archivo temporal de markdown
            os.remove(md_path)

            return f"""
✅ Formulario rellenado exitosamente con pandoc

**Documento generado**: {output_path}

**Modificaciones realizadas**:
- Razón social: {razon_social}
- RUT: {rut}
- Representante legal: {representante_legal}

**Proceso**:
1. Word → Markdown
2. Modificación de Markdown con regex
3. Markdown → Word con --reference-doc

**⚠️ IMPORTANTE**: Verifica manualmente el documento generado para confirmar que:
- Los datos están en las celdas correctas
- No hay redundancias
- El formato se preservó correctamente

Archivo listo para descarga.
"""
        else:
            return f"❌ Error: El archivo de salida no fue creado: {output_path}"

    except subprocess.CalledProcessError as e:
        return f"❌ Error en conversión con pandoc: {e.stderr.decode() if e.stderr else str(e)}"
    except Exception as e:
        return f"❌ Error inesperado: {str(e)}"
