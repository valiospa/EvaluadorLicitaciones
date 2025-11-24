"""
Tests para la herramienta consultar_datos_oferente.

Para ejecutar: uv run pytest agent/tools/test_consultar_datos_oferente.py
"""

import pytest
import json
import os
from unittest.mock import patch, mock_open
from agent.tools.consultar_datos_oferente import consultar_datos_oferente


class TestConsultarDatosOferente:
    """Tests para la función consultar_datos_oferente."""

    def test_consultar_datos_oferente_returns_valid_json(self):
        """Verifica que la herramienta retorna JSON válido."""
        resultado = consultar_datos_oferente()

        # Verificar que es un string
        assert isinstance(resultado, str)

        # Verificar que se puede parsear como JSON
        datos = json.loads(resultado)
        assert isinstance(datos, dict)

    def test_consultar_datos_oferente_has_required_fields(self):
        """Verifica que el JSON contiene los campos obligatorios."""
        resultado = consultar_datos_oferente()
        datos = json.loads(resultado)

        # Campos obligatorios de la empresa
        assert "razon_social" in datos
        assert "rut" in datos
        assert "direccion" in datos

        # Datos del representante legal
        assert "datos_representante_legal" in datos
        rep_legal = datos["datos_representante_legal"]
        assert "nombre" in rep_legal
        assert "rut" in rep_legal

    def test_consultar_datos_oferente_complete_structure(self):
        """Verifica la estructura completa del JSON."""
        resultado = consultar_datos_oferente()
        datos = json.loads(resultado)

        # Información de la empresa (solo los campos que existen en el JSON)
        campos_empresa = ["razon_social", "nombre_corto", "rut", "direccion"]
        for campo in campos_empresa:
            assert campo in datos, f"Falta el campo '{campo}' en los datos del oferente"

        # Datos del representante legal (solo los campos que existen en el JSON)
        rep_legal = datos["datos_representante_legal"]
        campos_rep_legal = ["nombre", "rut"]
        for campo in campos_rep_legal:
            assert campo in rep_legal, f"Falta el campo '{campo}' en datos del representante legal"

    def test_consultar_datos_oferente_values(self):
        """Verifica que los valores sean correctos."""
        resultado = consultar_datos_oferente()
        datos = json.loads(resultado)

        # Verificar algunos valores clave
        assert datos["razon_social"] == "Sociedad Profesional Valio Limitada"
        assert datos["rut"] == "77.714.387-5"
        assert datos["nombre_corto"] == "Valio"

        rep_legal = datos["datos_representante_legal"]
        assert rep_legal["nombre"] == "Rodrigo Quilodrán Lagos"
        assert rep_legal["rut"] == "13.378.119-6"

    def test_consultar_datos_oferente_no_sensitive_data(self):
        """Verifica que no incluya datos sensibles como información bancaria."""
        resultado = consultar_datos_oferente()
        datos = json.loads(resultado)

        # No debe tener información bancaria
        assert "datos_bancarios" not in datos
        assert "banco" not in datos
        assert "numero_cuenta" not in datos

    def test_consultar_datos_oferente_utf8_encoding(self):
        """Verifica que el encoding UTF-8 funcione correctamente con caracteres especiales."""
        resultado = consultar_datos_oferente()
        datos = json.loads(resultado)

        # Verificar que los caracteres especiales se manejan correctamente
        assert "ó" in datos["datos_representante_legal"]["nombre"]  # Rodrigo Quilodrán

    @patch('os.path.exists')
    def test_consultar_datos_oferente_file_not_found(self, mock_exists):
        """Verifica el manejo de error cuando el archivo no existe."""
        mock_exists.return_value = False

        with pytest.raises(FileNotFoundError) as exc_info:
            consultar_datos_oferente()

        assert "No se encontró el archivo" in str(exc_info.value)
        assert "datos_oferente.json" in str(exc_info.value)

    @patch('builtins.open', side_effect=json.JSONDecodeError("Invalid JSON", "", 0))
    @patch('os.path.exists', return_value=True)
    def test_consultar_datos_oferente_invalid_json(self, mock_exists, mock_open_func):
        """Verifica el manejo de error cuando el JSON está mal formado."""
        with pytest.raises(json.JSONDecodeError) as exc_info:
            consultar_datos_oferente()

        assert "Error al parsear" in str(exc_info.value)

    def test_consultar_datos_oferente_json_formatting(self):
        """Verifica que el JSON retornado esté bien formateado."""
        resultado = consultar_datos_oferente()

        # Verificar que tiene indentación (JSON pretty-printed)
        assert "\n" in resultado
        assert "  " in resultado  # Indentación de 2 espacios

        # Verificar que se puede parsear
        datos = json.loads(resultado)
        assert isinstance(datos, dict)

    def test_consultar_datos_oferente_consistency(self):
        """Verifica que múltiples llamadas retornen los mismos datos."""
        resultado1 = consultar_datos_oferente()
        resultado2 = consultar_datos_oferente()

        datos1 = json.loads(resultado1)
        datos2 = json.loads(resultado2)

        assert datos1 == datos2

    def test_consultar_datos_oferente_returns_string(self):
        """Verifica que la función retorna un string, no un dict."""
        resultado = consultar_datos_oferente()

        # Debe ser un string, no un dict
        assert isinstance(resultado, str)
        assert not isinstance(resultado, dict)

        # Pero debe ser parseable a dict
        datos = json.loads(resultado)
        assert isinstance(datos, dict)
