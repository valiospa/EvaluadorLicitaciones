"""
Unit tests for extraer_datos_equipo.py

Tests CV data extraction from Markdown format.
"""

import json
import pytest
from unittest.mock import AsyncMock

from agent.tools.extraer_datos_equipo import (
    extraer_datos_cv,
    _extraer_nombre,
    _extraer_nacionalidad,
    _extraer_educacion,
    _extraer_conocimientos,
    _extraer_certificaciones,
    _extraer_experiencia_laboral,
)


# Sample CV Markdown for testing
SAMPLE_CV_COMPLETE = """
<!-- [NOMBRE_CANDIDATO] - Juan Pérez García -->

## Juan Pérez García

### Información Personal

**Nacionalidad:** Chilena

### Información Académica

- **Ingeniero Civil en Informática**, Universidad de Chile (2015)
- **Magíster en Ciencias de la Computación**, Universidad de Chile (2017)

### Conocimientos

- Python, Django, FastAPI
- Google Cloud Platform
- Docker, Kubernetes
- PostgreSQL, MongoDB

### Cursos y Certificaciones

- Google Cloud Certified Professional Cloud Architect (2022)
- AWS Solutions Architect Associate (2021)

### Experiencia Laboral

**Periodo:** Enero 2020 – a la fecha
**Empresa:** Valio
**Cargo:** Arquitecto de Software Senior
**Cliente:** Banco de Chile
**Descripción:** Diseño e implementación de arquitectura cloud para sistema de pagos.

**Periodo:** Marzo 2018 – Diciembre 2019
**Empresa:** TechCorp
**Cargo:** Desarrollador Full Stack
**Descripción:** Desarrollo de aplicaciones web usando Django y React.
"""

SAMPLE_CV_H2_ONLY = """
## María González López

### Información Personal

**Nacionalidad:** Chilena

### Información Académica

- **Ingeniera Comercial**, Universidad Católica (2016)
"""

SAMPLE_CV_MISSING_NAME = """
### Información Personal

**Nacionalidad:** Chilena
"""


@pytest.mark.asyncio
async def test_extraer_datos_cv_complete():
    """Test extracting all data from a complete CV."""
    tool_context = AsyncMock()

    result = await extraer_datos_cv(tool_context, SAMPLE_CV_COMPLETE)
    datos = json.loads(result)

    # Verificar nombre
    assert datos["nombre_completo"] == "Juan Pérez García"

    # Verificar nacionalidad
    assert datos["nacionalidad"] == "Chilena"

    # Verificar educación
    assert len(datos["educacion"]) == 2
    assert datos["educacion"][0]["titulo"] == "Ingeniero Civil en Informática"
    assert datos["educacion"][0]["institucion"] == "Universidad de Chile"
    assert datos["educacion"][0]["anio"] == "2015"

    # Verificar conocimientos
    assert len(datos["conocimientos"]) == 4
    assert "Python, Django, FastAPI" in datos["conocimientos"]

    # Verificar certificaciones
    assert len(datos["certificaciones"]) == 2
    assert any("Google Cloud" in cert for cert in datos["certificaciones"])

    # Verificar experiencia laboral
    assert len(datos["experiencia_laboral"]) == 2
    exp1 = datos["experiencia_laboral"][0]
    assert exp1["periodo"] == "Enero 2020 – a la fecha"
    assert exp1["empresa"] == "Valio"
    assert exp1["cargo"] == "Arquitecto de Software Senior"
    assert exp1["cliente"] == "Banco de Chile"
    assert "arquitectura cloud" in exp1["descripcion"].lower()


@pytest.mark.asyncio
async def test_extraer_datos_cv_missing_name():
    """Test error handling when name is missing."""
    tool_context = AsyncMock()

    result = await extraer_datos_cv(tool_context, SAMPLE_CV_MISSING_NAME)
    datos = json.loads(result)

    assert "error" in datos
    assert "nombre" in datos["error"].lower()


def test_extraer_nombre_from_comment():
    """Test extracting name from HTML comment."""
    cv = "<!-- [NOMBRE_CANDIDATO] - Juan Pérez García -->\n## Otro Texto"
    nombre = _extraer_nombre(cv)
    assert nombre == "Juan Pérez García"


def test_extraer_nombre_from_h2():
    """Test extracting name from H2 header (fallback)."""
    nombre = _extraer_nombre(SAMPLE_CV_H2_ONLY)
    assert nombre == "María González López"


def test_extraer_nombre_missing():
    """Test that None is returned when name is missing."""
    cv = "### Some Section\nContent without name"
    nombre = _extraer_nombre(cv)
    assert nombre is None


def test_extraer_nacionalidad():
    """Test extracting nationality."""
    nacionalidad = _extraer_nacionalidad(SAMPLE_CV_COMPLETE)
    assert nacionalidad == "Chilena"


def test_extraer_nacionalidad_missing():
    """Test empty string when nationality section is missing."""
    cv = "## Nombre\n### Otra Sección"
    nacionalidad = _extraer_nacionalidad(cv)
    assert nacionalidad == ""


def test_extraer_educacion():
    """Test extracting education entries."""
    educacion = _extraer_educacion(SAMPLE_CV_COMPLETE)
    assert len(educacion) == 2
    assert educacion[0]["titulo"] == "Ingeniero Civil en Informática"
    assert educacion[0]["institucion"] == "Universidad de Chile"
    assert educacion[0]["anio"] == "2015"
    assert educacion[1]["titulo"] == "Magíster en Ciencias de la Computación"


def test_extraer_educacion_missing():
    """Test empty list when education section is missing."""
    cv = "## Nombre\n### Otra Sección"
    educacion = _extraer_educacion(cv)
    assert educacion == []


def test_extraer_conocimientos():
    """Test extracting skills."""
    conocimientos = _extraer_conocimientos(SAMPLE_CV_COMPLETE)
    assert len(conocimientos) == 4
    assert "Python, Django, FastAPI" in conocimientos
    assert "Google Cloud Platform" in conocimientos


def test_extraer_conocimientos_missing():
    """Test empty list when skills section is missing."""
    cv = "## Nombre\n### Otra Sección"
    conocimientos = _extraer_conocimientos(cv)
    assert conocimientos == []


def test_extraer_certificaciones():
    """Test extracting certifications."""
    certificaciones = _extraer_certificaciones(SAMPLE_CV_COMPLETE)
    assert len(certificaciones) == 2
    assert any("Google Cloud" in cert for cert in certificaciones)
    assert any("AWS" in cert for cert in certificaciones)


def test_extraer_certificaciones_missing():
    """Test empty list when certifications section is missing."""
    cv = "## Nombre\n### Otra Sección"
    certificaciones = _extraer_certificaciones(cv)
    assert certificaciones == []


def test_extraer_experiencia_laboral():
    """Test extracting work experience."""
    experiencias = _extraer_experiencia_laboral(SAMPLE_CV_COMPLETE)
    assert len(experiencias) == 2

    # Primera experiencia (con cliente)
    exp1 = experiencias[0]
    assert exp1["periodo"] == "Enero 2020 – a la fecha"
    assert exp1["empresa"] == "Valio"
    assert exp1["cargo"] == "Arquitecto de Software Senior"
    assert exp1["cliente"] == "Banco de Chile"
    assert "arquitectura cloud" in exp1["descripcion"].lower()

    # Segunda experiencia (sin cliente)
    exp2 = experiencias[1]
    assert exp2["periodo"] == "Marzo 2018 – Diciembre 2019"
    assert exp2["empresa"] == "TechCorp"
    assert exp2["cargo"] == "Desarrollador Full Stack"
    assert "cliente" not in exp2  # Campo opcional


def test_extraer_experiencia_laboral_missing():
    """Test empty list when experience section is missing."""
    cv = "## Nombre\n### Otra Sección"
    experiencias = _extraer_experiencia_laboral(cv)
    assert experiencias == []


def test_extraer_experiencia_laboral_malformed():
    """Test handling of malformed experience entries."""
    cv = """
### Experiencia Laboral

**Periodo:** Enero 2020
**Empresa:** Valio
# Missing Cargo

**Periodo:** Marzo 2018
# Missing Empresa
"""
    experiencias = _extraer_experiencia_laboral(cv)
    # Solo debe extraer entradas con periodo Y empresa
    assert len(experiencias) == 1
    assert experiencias[0]["empresa"] == "Valio"


@pytest.mark.asyncio
async def test_extraer_datos_cv_exception_handling():
    """Test that exceptions are caught and returned as error JSON."""
    tool_context = AsyncMock()

    # CV mal formado que podría causar excepciones
    cv_malformed = None

    result = await extraer_datos_cv(tool_context, cv_malformed)
    datos = json.loads(result)

    assert "error" in datos
    assert "Error al procesar el CV" in datos["error"]
