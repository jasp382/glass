"""
Something to Geometry
"""

from __future__ import annotations

def xycols_to_geom(db: str, intbl: str, x_col: str, y_col: str, outtable: str, geom_field: str = 'geom', epsg: int = 4326) -> str:
    """
    Create a PostGIS table with a point geometry built from X and Y columns.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    intbl : str
        Input table.
    x_col : str
        X column.
    y_col : str
        Y column.
    outtable : str
        Output table.
    geom_field : str, default 'geom'
        Geometry column.
    epsg : int, default 4326
        EPSG code of the coordinates.

    Returns
    -------
    str
        ``outtable``.
    """
    
    from glass.sql.q import q_to_ntbl
    
    return q_to_ntbl(db, outtable, (
        "SELECT *, ST_SetSRID(ST_MakePoint({}, {}), {}) AS {} "
        "FROM {}"
    ).format(
        x_col, y_col, str(epsg), geom_field, intbl
    ), api='psql')

