import os
import sys
import importlib.util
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

def test_consultar_experiencias_remueve_columnas(tmp_path):
    # Copia el CSV original a un directorio temporal para no afectar los datos reales
    original_csv = os.path.abspath(os.path.join(os.path.dirname(__file__), 'Resumen_Experiencias_Valio.csv'))
    temp_csv = tmp_path / 'Resumen_Experiencias_Valio.csv'
    with open(original_csv, 'rb') as src, open(temp_csv, 'wb') as dst:
        dst.write(src.read())

    # Monkeypatch para que la función lea del tmp_path
    import consultar_experiencias_valio
    # Monkeypatch __file__ en el módulo para que apunte al CSV temporal
    old_file = consultar_experiencias_valio.__file__
    consultar_experiencias_valio.__file__ = str(temp_csv)

    try:
        csv_string = consultar_experiencias_valio.consultar_experiencias()
        from io import StringIO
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
        df_original = pd.read_csv(temp_csv, encoding='utf-8', sep=';')
        if not df_original.empty:
            assert not df.empty, "El CSV filtrado no debería estar vacío si el original tiene datos."
    finally:
        consultar_experiencias_valio.__file__ = old_file
