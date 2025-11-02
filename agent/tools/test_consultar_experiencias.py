import os
import sys
import importlib.util
from io import StringIO
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

# Asegura que el directorio actual esté en sys.path
sys.path.insert(0, os.path.dirname(__file__))

spec = importlib.util.spec_from_file_location(
    "consultar_experiencias_valio",
    os.path.join(os.path.dirname(__file__), "consultar_experiencias_valio.py")
)
consultar_experiencias_valio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(consultar_experiencias_valio)
consultar_experiencias = consultar_experiencias_valio.consultar_experiencias

SPREADSHEET_ID = "TEST_SPREADSHEET_ID"
COLUMNAS_NO_DESEADAS = [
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
SAMPLE_HEADERS = [
    'Cliente',
    'Servicio',
    'Monto',
    'Fuente Documento',
    'Fecha',
]
SAMPLE_ROWS = [
    ['Empresa A', 'Implementación ERP', '100000', 'portal', '2024-01-01'],
    ['Empresa B', 'Capacitación', '5000', 'correo', '2024-02-10'],
]
SAMPLE_DATA = [SAMPLE_HEADERS] + SAMPLE_ROWS


def test_consultar_experiencias_remueve_columnas():
    mock_credentials = MagicMock()
    mock_client = MagicMock()
    mock_spreadsheet = MagicMock()
    mock_worksheet = MagicMock()
    mock_worksheet.get_all_values.return_value = SAMPLE_DATA
    mock_spreadsheet.get_worksheet.return_value = mock_worksheet
    mock_client.open_by_key.return_value = mock_spreadsheet

    expected_scopes = [
        'https://www.googleapis.com/auth/spreadsheets.readonly',
        'https://www.googleapis.com/auth/drive.readonly',
    ]

    with patch.object(consultar_experiencias_valio, 'EXPERIENCIA_VALIO_SPREADSHEET_ID', SPREADSHEET_ID):
        with patch.dict(
            'consultar_experiencias_valio.os.environ',
            {
                'GOOGLE_APPLICATION_CREDENTIALS': '/path/to/service-account.json',
                'EXPERIENCIA_VALIO_SPREADSHEET_ID': SPREADSHEET_ID,
            },
            clear=False,
        ):
            with patch('consultar_experiencias_valio.service_account.Credentials.from_service_account_file',
                       return_value=mock_credentials) as mock_credentials_from_file:
                with patch('consultar_experiencias_valio.gspread.authorize', return_value=mock_client) as mock_authorize:
                    csv_string = consultar_experiencias()

    mock_credentials_from_file.assert_called_once_with('/path/to/service-account.json', scopes=expected_scopes)
    mock_authorize.assert_called_once_with(mock_credentials)
    mock_client.open_by_key.assert_called_once_with(SPREADSHEET_ID)
    mock_spreadsheet.get_worksheet.assert_called_once_with(0)
    mock_worksheet.get_all_values.assert_called_once()

    df = pd.read_csv(StringIO(csv_string), encoding='utf-8', sep=';')

    for col in COLUMNAS_NO_DESEADAS:
        assert col not in df.columns, f"La columna '{col}' no debería estar en el resultado."

    assert list(df.columns) == ['Servicio', 'Monto', 'Fecha']
    assert len(df) == len(SAMPLE_ROWS)


def test_consultar_experiencias_sin_credenciales():
    with patch.object(consultar_experiencias_valio, 'EXPERIENCIA_VALIO_SPREADSHEET_ID', SPREADSHEET_ID):
        with patch.dict(
            'consultar_experiencias_valio.os.environ',
            {
                'GOOGLE_APPLICATION_CREDENTIALS': '',
                'EXPERIENCIA_VALIO_SPREADSHEET_ID': SPREADSHEET_ID,
            },
            clear=False,
        ):
            with patch('consultar_experiencias_valio.service_account.Credentials.from_service_account_file') as mock_credentials_from_file:
                with patch('consultar_experiencias_valio.gspread.authorize') as mock_authorize:
                    with pytest.raises(ValueError, match="La variable de entorno GOOGLE_APPLICATION_CREDENTIALS no está configurada"):
                        consultar_experiencias()

    mock_credentials_from_file.assert_not_called()
    mock_authorize.assert_not_called()


def test_consultar_experiencias_sin_spreadsheet_id():
    mock_credentials = MagicMock()
    mock_client = MagicMock()

    with patch.object(consultar_experiencias_valio, 'EXPERIENCIA_VALIO_SPREADSHEET_ID', ''):
        with patch.dict(
            'consultar_experiencias_valio.os.environ',
            {
                'GOOGLE_APPLICATION_CREDENTIALS': '/path/to/service-account.json',
                'EXPERIENCIA_VALIO_SPREADSHEET_ID': '',
            },
            clear=False,
        ):
            with patch('consultar_experiencias_valio.service_account.Credentials.from_service_account_file', return_value=mock_credentials) as mock_credentials_from_file:
                with patch('consultar_experiencias_valio.gspread.authorize', return_value=mock_client):
                    with pytest.raises(ValueError, match="La variable de entorno EXPERIENCIA_VALIO_SPREADSHEET_ID no está configurada"):
                        consultar_experiencias()

    mock_credentials_from_file.assert_called_once()
    mock_client.open_by_key.assert_not_called()
