import os
import pandas as pd


def consultar_experiencias() -> str:
    """
    Herramienta para acceder a la base de experiencias de Valio como un CSV en formato string.

    Returns:
        Un string con el contenido del CSV filtrado, listo para ser consumido o procesado.
    """
    csv_path = os.path.join(os.path.dirname(__file__), 'Resumen_Experiencias_Valio.csv')
    columnas_no_deseadas = [
        'Cliente',
        'RUT Cliente',
        'Representante Cliente',
        'Cargo Representante',
        'Correo Representante',
        'Teléfono',
        'Profesionales',
        'Nº OC',
        'Nº Factura',
        'Empresa Prestadora',
        'Fuente Documento',
    ]
    df = pd.read_csv(csv_path, encoding='utf-8', sep=';')
    df_filtrado = df.drop(columns=[col for col in columnas_no_deseadas if col in df.columns])
    return df_filtrado.to_csv(index=False, encoding='utf-8', sep=';')

