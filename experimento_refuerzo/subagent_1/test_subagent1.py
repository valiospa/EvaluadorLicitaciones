"""
Script de prueba para Subagent 1
"""
import sys
import os

# Agregar el directorio raíz al path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

try:
    from experimento_refuerzo.subagent_1.agente_subagent1 import agente_subagent1

    document_path = os.path.join(os.path.dirname(__file__), "ANEXOS_ECO.docx")

    print("=" * 80)
    print("SUBAGENT 1: OPTIMIZACIÓN MCP WORD SERVER")
    print("=" * 80)
    print(f"✅ Agente: {agente_subagent1.name}")
    print(f"✅ Documento: {document_path}")
    print(f"✅ Herramientas: {len(agente_subagent1.tools) if hasattr(agente_subagent1, 'tools') else 0}")
    print("=" * 80)
    print("\n📋 INSTRUCCIONES DE USO:")
    print("\n1. Ejecutar con ADK web:")
    print("   cd experimento_refuerzo/subagent_1")
    print("   uv run adk web --session_service_uri=sqlite:///sessions_subagent1.sqlite")
    print("\n2. En el chat, enviar:")
    print(f'   "Rellena el formulario: {document_path}"')
    print("\n3. Esperar resultado y verificar:")
    print("   - RUT aparece exactamente 1 vez")
    print("   - VALOR TOTAL BRUTO sin modificar")
    print("   - Datos en columnas correctas")
    print("\n" + "=" * 80)

except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
