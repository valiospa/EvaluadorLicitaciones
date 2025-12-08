"""
Script de prueba simple para ejecutar el agente de rellenado de formularios
"""
import sys
import os

# Agregar el directorio raíz al path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from experimento_refuerzo.agente_exp_refuerzo.agent import root_agent

# Ruta del documento a rellenar
document_path = os.path.join(os.path.dirname(__file__), "ANEXOS_ECO.docx")

# Mensaje de prueba
test_message = f"""
Por favor, rellena el formulario ubicado en la siguiente ruta:

{document_path}

Sigue estos pasos:
1. Analiza el documento con word__get_document_text
2. Obtén los datos del oferente con consultar_datos_oferente
3. Rellena los campos usando estrategia de reemplazo contextual
4. Verifica que no haya redundancias (especialmente el RUT)
5. Guarda el documento con save_file_as_artifact

**IMPORTANTE**: Verifica que el RUT "77.714.387-5" aparezca EXACTAMENTE 1 vez en el documento final.
"""

print("=" * 80)
print("EJECUTANDO AGENTE EXPERIMENTAL DE RELLENADO")
print("=" * 80)
print(f"Documento: {document_path}")
print(f"Agente: {root_agent.name}")
print("=" * 80)

# Ejecutar agente
try:
    from google.adk.agents.callback_context import CallbackContext

    # Crear contexto básico
    context = CallbackContext(
        user_id="test_user",
        session_id="test_session",
        state={},
    )

    # Enviar mensaje al agente
    response = root_agent.send_message(
        message=test_message,
        context=context,
    )

    print("\n" + "=" * 80)
    print("RESPUESTA DEL AGENTE")
    print("=" * 80)
    print(response)
    print("=" * 80)

except Exception as e:
    print(f"\n❌ Error al ejecutar agente: {e}")
    import traceback
    traceback.print_exc()
