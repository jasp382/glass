"""
Tools for process geographic data on PostGIS
"""

from __future__ import annotations


def st_buffer(db: str, inTbl: str, bfDist: float | str, geomCol: str, output: str | None = None,
              bufferField: str = "geometry", whrClause: str | None = None, dissolve: str | None = None,
              cols_select: str | list[str] | None = None, outTblIsFile: bool | None = None,
              olyr: str | None = None) -> str:
    """
    Buffer PostGIS geometries.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    inTbl : str
        Input table.
    bfDist : float or str
        Distance or distance column.
    geomCol : str
        Geometry column.
    output : str, optional
        Output table or file; if omitted, the SQL query is returned.
    bufferField : str, default "geometry"
        Output geometry column.
    whrClause : str, optional
        SQL condition.
    dissolve : str, optional
        ``'ALL'`` dissolves everything; ``'SEL'`` dissolves by ``cols_select``.
    cols_select : str or list of str, optional
        Columns to keep.
    outTblIsFile : bool, optional
        ``output`` is a file.
    olyr : str, optional
        Output layer.

    Returns
    -------
    str
        Output table/file, or the SQL query.
    """
    
    from glass.pys import obj_to_lst
    
    dissolve = dissolve if dissolve == "ALL" or dissolve == 'SEL' else None

    dissolve = "ALL" if dissolve == 'SEL' and not cols_select else dissolve
    
    selcols = " " if not cols_select or dissolve == 'ALL' else \
        f" {', '.join(obj_to_lst(cols_select))}, "
    
    bf_start = "ST_Buffer(" if not dissolve else \
        "ST_UnaryUnion(ST_Collect(ST_Buffer("
    
    bf_end = ")" if not dissolve else ")))"

    whr = "" if not whrClause else f" WHERE {whrClause}"

    gby = selcols[1:-2] if cols_select and dissolve == 'SEL' else ""
    
    gby = gby if not gby else f" GROUP BY {gby}"
    
    Q = (
        f"SELECT{selcols}{bf_start}{geomCol}, {bfDist}"
        f"{bf_end} AS {bufferField} "
        f"FROM {inTbl} AS bft{whr}{gby}"
    )
    
    if output and not outTblIsFile:
        from glass.sql.q import q_to_ntbl
        
        outTbl = q_to_ntbl(db, output, Q, api='psql')

        return outTbl
    
    elif output and outTblIsFile:
        from glass.it.shp import dbtbl_to_shp
        
        dbtbl_to_shp(
            db, Q, bufferField, output, api='ogr2ogr',
            tableIsQuery=True, olyr=olyr
        )

        return output
    
    else:
        return Q


def splite_buffer(db: str, table: str, dist: float | str, geomField: str, outTbl: str,
                  cols_select: str | list[str] | None = None, bufferField: str = "geometry",
                  whrClause: str | None = None, outTblIsFile: bool | None = None,
                  dissolve: str | list[str] | None = None) -> str:
    """
    Buffer SpatiaLite geometries.

    Parameters
    ----------
    db : str
        SQLite file.
    table : str
        Input table.
    dist : float or str
        Distance or distance column.
    geomField : str
        Geometry column.
    outTbl : str
        Output table or file.
    cols_select : str or list of str, optional
        Columns to keep.
    bufferField : str, default "geometry"
        Output geometry column.
    whrClause : str, optional
        SQL condition.
    outTblIsFile : bool, optional
        ``outTbl`` is a file.
    dissolve : str or list of str, optional
        ``'ALL'`` dissolves everything; columns dissolve by those columns.

    Returns
    -------
    str
        ``outTbl``.
    """
    
    from glass.pys import obj_to_lst
    
    dissolve = obj_to_lst(dissolve) if dissolve != "ALL" else "ALL"

    sel = " " if not cols_select else f" {', '.join(obj_to_lst(cols_select))}, "

    bfstart = "ST_Buffer(" if not dissolve else "ST_UnaryUnion(ST_Collect(ST_Buffer("
    bfend   = ")" if not dissolve else ")))"

    whr="" if not whrClause else f" WHERE {whrClause}"

    gby = "" if not dissolve or dissolve == "ALL" else f" GROUP BY {', '.join(dissolve)}"
    
    sql = (
        f"SELECT{sel}{bfstart}{geomField}, "
        f"{str(dist)}{bfend} AS {bufferField} "
        f"FROM {table}{whr}{gby}"
    )
    
    if outTblIsFile:
        from glass.dtt.filter import sel_by_attr
        
        sel_by_attr(db, sql, outTbl, api_gis='ogr')
    
    else:
        from glass.sql.q import q_to_ntbl
        
        q_to_ntbl(db, outTbl, sql, api='ogr2ogr')
    
    return outTbl

