"""
Herramienta para consultar los datos del oferente (Valio).

Esta herramienta carga los datos del oferente desde un archivo JSON local
y los retorna en formato string JSON para que el agente pueda utilizarlos
al rellenar formularios de licitación.
"""

import json
import os


def consultar_datos_oferente() -> str:
    """
    Consulta los datos del oferente (Valio) desde un archivo JSON local.

    Returns:
        str: String JSON formateado con los datos del oferente, incluyendo:
            - Información de la empresa (razón social, RUT, dirección, contacto)
            - Datos del representante legal (nombre, RUT, cargo, contacto)

    Raises:
        FileNotFoundError: Si el archivo de datos no existe
        json.JSONDecodeError: Si el archivo JSON está mal formado

    Example:
        >>> datos = consultar_datos_oferente()
        >>> print(datos)
        {
          "razon_social": "Sociedad Profesional Valio Limitada",
          "rut": "77.714.387-5",
          ...
        }
    """
    # Obtener la ruta al archivo de datos (relativa a este módulo)
    current_dir = os.path.dirname(os.path.abspath(__file__))
    datos_path = os.path.join(current_dir, 'datos_oferente.json')

    # Verificar que el archivo existe
    if not os.path.exists(datos_path):
        raise FileNotFoundError(
            f"No se encontró el archivo de datos del oferente en: {datos_path}\n"
            "Asegúrate de que el archivo 'datos_oferente.json' existe en agent/tools/"
        )

    # Leer y parsear el archivo JSON
    try:
        with open(datos_path, 'r', encoding='utf-8') as f:
            datos = json.load(f)

        # Retornar como JSON string formateado para mejor legibilidad
        return json.dumps(datos, indent=2, ensure_ascii=False)

    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(
            f"Error al parsear el archivo JSON de datos del oferente: {e.msg}",
            e.doc,
            e.pos
        )
    except Exception as e:
        raise Exception(f"Error inesperado al leer los datos del oferente: {str(e)}")
