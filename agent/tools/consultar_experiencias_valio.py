import os
import pandas as pd
import gspread
from google.oauth2 import service_account


EXPERIENCIA_VALIO_SPREADSHEET_ID = os.getenv('EXPERIENCIA_VALIO_SPREADSHEET_ID')


def consultar_experiencias() -> str:
    """
    Herramienta para acceder a la base de experiencias de Valio como un CSV en formato string.
    Los datos se cargan desde una hoja de cálculo de Google Spreadsheet.

    Returns:
        Un string con el contenido del CSV filtrado, listo para ser consumido o procesado.
    """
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

    # Autenticación con Google Sheets API usando Service Account
    credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    if not credentials_path:
        raise ValueError("La variable de entorno GOOGLE_APPLICATION_CREDENTIALS no está configurada")

    # Definir los scopes necesarios para Google Sheets API
    scopes = [
        'https://www.googleapis.com/auth/spreadsheets.readonly',
        'https://www.googleapis.com/auth/drive.readonly'
    ]

    credentials = service_account.Credentials.from_service_account_file(
        credentials_path, scopes=scopes
    )
    client = gspread.authorize(credentials)

    spreadsheet_id = EXPERIENCIA_VALIO_SPREADSHEET_ID or os.getenv('EXPERIENCIA_VALIO_SPREADSHEET_ID')
    if not spreadsheet_id:
        raise ValueError("La variable de entorno EXPERIENCIA_VALIO_SPREADSHEET_ID no está configurada")

    # Abrir la hoja de cálculo y obtener la primera hoja
    spreadsheet = client.open_by_key(spreadsheet_id)
    worksheet = spreadsheet.get_worksheet(0)
    
    # Obtener todos los valores como lista de listas
    data = worksheet.get_all_values()
    
    # Convertir a DataFrame (primera fila como encabezados)
    if not data:
        return pd.DataFrame().to_csv(index=False, encoding='utf-8', sep=';')
    
    df = pd.DataFrame(data[1:], columns=data[0])
    
    # Filtrar columnas no deseadas
    df_filtrado = df.drop(columns=[col for col in columnas_no_deseadas if col in df.columns])
    
    return df_filtrado.to_csv(index=False, encoding='utf-8', sep=';')
