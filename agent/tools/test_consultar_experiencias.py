import os
import sys
import importlib.util
import pandas as pd
import pytest
from unittest.mock import Mock, patch, MagicMock
from io import StringIO

# Asegura que el directorio actual esté en sys.path
sys.path.insert(0, os.path.dirname(__file__))

spec = importlib.util.spec_from_file_location(
    "consultar_experiencias_valio",
    os.path.join(os.path.dirname(__file__), "consultar_experiencias_valio.py")
)
consultar_experiencias_valio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(consultar_experiencias_valio)
consultar_experiencias = consultar_experiencias_valio.consultar_experiencias


def test_consultar_experiencias_remueve_columnas():
    # Cargar datos de prueba desde el CSV de referencia
    original_csv = os.path.abspath(os.path.join(os.path.dirname(__file__), 'Resumen_Experiencias_Valio.csv'))
    df_original = pd.read_csv(original_csv, encoding='utf-8', sep=';')
    
    # Convertir el DataFrame a lista de listas (como lo devuelve Google Sheets API)
    headers = df_original.columns.tolist()
    data_rows = df_original.values.tolist()
    # Convertir todos los valores a strings (como lo hace Google Sheets)
    data_rows = [[str(val) for val in row] for row in data_rows]
    mock_data = [headers] + data_rows
    
    # Crear mocks para Google Sheets API
    mock_worksheet = MagicMock()
    mock_worksheet.get_all_values.return_value = mock_data
    
    mock_spreadsheet = MagicMock()
    mock_spreadsheet.get_worksheet.return_value = mock_worksheet
    
    mock_client = MagicMock()
    mock_client.open_by_key.return_value = mock_spreadsheet
    
    mock_credentials = MagicMock()
    
    # Aplicar los mocks para la nueva autenticación con Service Account
    with patch('consultar_experiencias_valio.os.getenv', return_value='/path/to/service-account.json'):
        with patch('consultar_experiencias_valio.service_account.Credentials.from_service_account_file', 
                   return_value=mock_credentials):
            with patch('consultar_experiencias_valio.gspread.authorize', return_value=mock_client):
                csv_string = consultar_experiencias_valio.consultar_experiencias()
                
                # Verificar que se llamaron los métodos correctos
                mock_client.open_by_key.assert_called_once_with('1nnkkXFTEb0mH68MlNCOv-1YAjNFzdGk7_RE4KCmPz9Y')
                mock_spreadsheet.get_worksheet.assert_called_once_with(0)
                mock_worksheet.get_all_values.assert_called_once()
                
                # Verificar el resultado
                df = pd.read_csv(StringIO(csv_string), encoding='utf-8', sep=';')
                columnas_no_deseadas = [
                    'Cliente', 'RUT Cliente', 'Representante Cliente', 'Cargo Representante',
                    'Correo Representante', 'Teléfono', 'Profesionales', 'Nº OC', 'Nº Factura',
                    'Empresa Prestadora', 'Fuente Documento'
                ]
                
                # Ninguna columna no deseada debe estar en el resultado
                for col in columnas_no_deseadas:
                    assert col not in df.columns, f"La columna '{col}' no debería estar en el resultado."
                
                # El CSV resultante debe tener al menos una fila si el original tenía filas
                if not df_original.empty:
                    assert not df.empty, "El CSV filtrado no debería estar vacío si el original tiene datos."


def test_consultar_experiencias_sin_credenciales():
    """Test que verifica el error cuando no se configuran las credenciales"""
    with patch('consultar_experiencias_valio.os.getenv', return_value=None):
        with pytest.raises(ValueError, match="La variable de entorno GOOGLE_APPLICATION_CREDENTIALS no está configurada"):
            consultar_experiencias_valio.consultar_experiencias()
