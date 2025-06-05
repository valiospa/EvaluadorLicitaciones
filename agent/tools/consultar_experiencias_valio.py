import sqlite3
from typing import Any, Dict, List, Optional


def consultar_experiencias(
    filtros: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    Permite consultar las experiencias del Oferente (Valio).
    Permite filtrar por cualquier columna, retornando los resultados como una lista de diccionarios.

    SQL Schema:
    ```sql
    CREATE TABLE experiencias (
        cliente TEXT,
        rut_cliente TEXT,
        representante_cliente TEXT,
        cargo_representante TEXT,
        correo_representante TEXT,
        telefono TEXT,
        nombre_servicio TEXT,
        resumen_servicio TEXT,
        descripcion_detallada TEXT,
        profesionales TEXT,
        fecha_inicio DATE,
        fecha_termino DATE,
        numero_oc TEXT,
        numero_factura TEXT,
        empresa_prestadora TEXT,
        fuente_documento TEXT
    );
    ```

    Args:
        filtros: Diccionario opcional de filtros {columna: valor}. Si es None, retorna todos los registros.

    Returns:
        Lista de diccionarios, cada uno representando una fila con la información de la experiencia.
    """
    DB_PATH = "sessions_db.sqlite"
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    query = "SELECT * FROM experiencias"
    params = []
    if filtros:
        clauses = []
        for k, v in filtros.items():
            clauses.append(f"{k} = ?")
            params.append(v)
        query += " WHERE " + " AND ".join(clauses)
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]
