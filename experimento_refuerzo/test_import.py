"""
Test simple de importación del agente
"""
import sys
import os

# Agregar el directorio raíz al path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

try:
    from experimento_refuerzo.agente_exp_refuerzo.agent import root_agent

    print("✅ Agente importado correctamente")
    print(f"   Nombre: {root_agent.name}")
    print(f"   Modelo: {root_agent.model}")
    print(f"   Descripción: {root_agent.description}")
    print(f"   Número de herramientas: {len(root_agent.tools) if hasattr(root_agent, 'tools') and root_agent.tools else 0}")

    if hasattr(root_agent, 'tools') and root_agent.tools:
        print("\n📋 Herramientas disponibles:")
        for i, tool in enumerate(root_agent.tools, 1):
            if hasattr(tool, 'name'):
                print(f"   {i}. {tool.name}")
            elif hasattr(tool, '__name__'):
                print(f"   {i}. {tool.__name__}")
            else:
                print(f"   {i}. {type(tool).__name__}")

    print("\n✅ Test de importación exitoso")

except Exception as e:
    print(f"❌ Error al importar agente: {e}")
    import traceback
    traceback.print_exc()
