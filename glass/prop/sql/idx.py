"""
Spatial indexes in PostgreSQL.
"""

from __future__ import annotations

def idx_for_geom(db_name: str, table: str, geomCol: str) -> str:
    """
    Create a GiST spatial index on a geometry column.

    The index is named ``<table>_<geomCol>_idx``.

    Parameters
    ----------
    db_name : str
        PostgreSQL database name.
    table : str
        Table name.
    geomCol : str
        Geometry column.

    Returns
    -------
    str
        ``table``.
    """
    
    from glass.sql.c import sqlcon
    
    con = sqlcon(db_name)
    cursor = con.cursor()
    
    cursor.execute((
        "CREATE INDEX {tbl}_{col}_idx ON {tbl} USING gist ({col})"
    ).format(tbl=table, col=geomCol))
    
    con.commit()
    
    cursor.close()
    con.close()
    
    return table

