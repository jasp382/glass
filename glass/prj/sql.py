"""
Projections in SQL
"""

from __future__ import annotations

def sql_proj(dbname: str, tbl: str, otbl: str, oepsg: int, cols: str | list[str] | None = None,
             geomCol: str | None = None, newGeom: str | None = None, whr: str | None = None,
             new_pk: str | None = None) -> str:
    """
    Reproject the geometries of a PostGIS table into a new table
    (``ST_Transform``).

    Parameters
    ----------
    dbname : str
        Database.
    tbl : str
        Input table.
    otbl : str
        Output table.
    oepsg : int
        Target EPSG code.
    cols : str or list of str, optional
        Columns to keep (all if omitted).
    geomCol : str, optional
        Input geometry column (``'geom'``).
    newGeom : str, optional
        Output geometry column (``'geom'``).
    whr : str, optional
        SQL condition (without ``WHERE``).
    new_pk : str, optional
        Primary key column to create in the output.

    Returns
    -------
    str
        Output table.
    """

    from glass.pys      import obj_to_lst
    from glass.sql.q import q_to_ntbl

    geomCol = 'geom' if not geomCol else geomCol
    newGeom = 'geom' if not newGeom else newGeom

    if not cols:
        from glass.prop.sql import cols_name

        cols = cols_name(dbname, tbl)

        cols.remove(geomCol)
    
    else:
        cols = obj_to_lst(cols)

        if geomCol in cols and geomCol == newGeom:
            cols.remove(geomCol)
            cols.append('{c} AS old_{c}'.format(c=geomCol))

    Q = (
        "SELECT {}, ST_Transform({}, {}) AS {} "
        "FROM {}{}"
    ).format(
        ", ".join(cols), geomCol, str(oepsg), newGeom, tbl,
        "" if not whr else " WHERE {}".format(whr)
    )

    otbl = q_to_ntbl(dbname, otbl, Q, api='psql')

    if new_pk:
        from glass.sql.k  import create_pk

        create_pk(dbname, otbl, new_pk)

    return otbl

