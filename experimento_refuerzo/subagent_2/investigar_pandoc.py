"""
Script de investigación: Viabilidad de pandoc para rellenado de formularios
"""
import subprocess
import os
import sys

document_path = os.path.join(os.path.dirname(__file__), "ANEXOS_ECO.docx")
md_path = os.path.join(os.path.dirname(__file__), "ANEXOS_ECO.md")
docx_roundtrip_path = os.path.join(os.path.dirname(__file__), "ANEXOS_ECO_roundtrip.docx")

print("=" * 80)
print("INVESTIGACIÓN: VIABILIDAD DE PANDOC")
print("=" * 80)

# Fase 1: Convertir Word → Markdown
print("\n📝 Fase 1: Convertir Word → Markdown")
try:
    subprocess.run([
        "pandoc",
        document_path,
        "-t", "markdown",
        "-o", md_path
    ], check=True)
    print(f"✅ Conversión exitosa: {md_path}")

    # Leer y mostrar el contenido
    with open(md_path, 'r', encoding='utf-8') as f:
        md_content = f.read()

    print("\n📄 Contenido del Markdown:")
    print("-" * 80)
    print(md_content[:1000])  # Primeros 1000 caracteres
    print("..." if len(md_content) > 1000 else "")
    print("-" * 80)

    # Análisis de estructura de tablas
    table_count = md_content.count('|')
    print(f"\n🔍 Análisis:")
    print(f"   - Líneas con pipes (|): {table_count}")
    print(f"   - Longitud total: {len(md_content)} caracteres")

except Exception as e:
    print(f"❌ Error en conversión: {e}")
    sys.exit(1)

# Fase 2: Convertir Markdown → Word (roundtrip test)
print("\n🔄 Fase 2: Convertir Markdown → Word (roundtrip test)")
try:
    subprocess.run([
        "pandoc",
        md_path,
        "-f", "markdown",
        "-o", docx_roundtrip_path,
        "--reference-doc", document_path
    ], check=True)
    print(f"✅ Conversión roundtrip exitosa: {docx_roundtrip_path}")
    print("   📋 Abre este archivo manualmente y compara con el original")

except Exception as e:
    print(f"❌ Error en roundtrip: {e}")
    sys.exit(1)

# Fase 3: Análisis de viabilidad
print("\n📊 Fase 3: Análisis de Viabilidad")
print("=" * 80)

# Verificar si las tablas se preservan
if '|' in md_content and '---' in md_content:
    print("✅ Las tablas fueron convertidas a formato Markdown")
    print("   Esto es BUENO - podemos manipular el texto fácilmente")
else:
    print("⚠️  Las tablas no tienen formato Markdown estándar")
    print("   Esto puede dificultar la manipulación precisa")

# Verificar campos clave
fields_to_check = [
    "Nombre del Oferente",
    "RUT",
    "VALOR TOTAL BRUTO",
    "REPRESENTANTE LEGAL"
]

print("\n🔍 Campos detectados en Markdown:")
for field in fields_to_check:
    if field in md_content:
        print(f"   ✅ {field} - Encontrado")
        # Mostrar contexto
        idx = md_content.find(field)
        context = md_content[max(0, idx-50):idx+100]
        print(f"      Contexto: ...{context}...")
    else:
        print(f"   ❌ {field} - NO encontrado")

# Recomendación
print("\n" + "=" * 80)
print("📋 RECOMENDACIÓN:")
print("=" * 80)

if '|' in md_content and all(field in md_content for field in fields_to_check):
    print("✅ PANDOC ES VIABLE para este caso de uso")
    print("\nPróximos pasos:")
    print("1. Crear herramienta para modificar el Markdown con precisión")
    print("2. Usar búsqueda/reemplazo en texto plano de Markdown")
    print("3. Convertir de vuelta a Word con --reference-doc")
    print("4. Verificar que el formato se preserva")
else:
    print("⚠️  PANDOC PUEDE NO SER VIABLE")
    print("\nRazones:")
    if '|' not in md_content:
        print("- Las tablas no se convirtieron correctamente a Markdown")
    missing_fields = [f for f in fields_to_check if f not in md_content]
    if missing_fields:
        print(f"- Campos faltantes: {', '.join(missing_fields)}")
    print("\nConsiderar enfoque alternativo (Subagent 3).")

print("\n" + "=" * 80)
print("Archivos generados:")
print(f"  - {md_path}")
print(f"  - {docx_roundtrip_path}")
print("Revisa manualmente el archivo roundtrip para confirmar viabilidad.")
print("=" * 80)
