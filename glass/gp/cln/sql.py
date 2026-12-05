"""
Clean Geometries
"""

from __future__ import annotations


def fix_geom(db: str, table: str, geom: str, out: str | None = None, colsSelect: str | list[str] | None = None,
             whr: str | None = None, method: str = 'linework', keepcollapsed: bool = False) -> str:
    """
    Repair invalid PostGIS geometries with ``ST_MakeValid`` (valid geometries
    are returned unchanged).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    table : str
        Input table.
    geom : str
        Geometry column.
    out : str, optional
        Output table; if omitted, the SQL query is returned.
    colsSelect : str or list of str, optional
        Columns to keep (all by default).
    whr : str, optional
        SQL condition.
    method : str, default 'linework'
        ``'linework'`` (nodes all lines and rebuilds) or ``'structure'`` (unions
        exterior rings and subtracts interior rings).
    keepcollapsed : bool, default False
        With ``'structure'``, keep components that collapse to a lower
        dimension.

    Returns
    -------
    str
        Output table, or the SQL query.

    Notes
    -----
    Requires PostGIS 3.2+ for the ``params`` argument of ``ST_MakeValid``.
    """
    
    from glass.sql.q import q_to_ntbl

    methods = ['linework', "structure"]
    method = method if method in methods else methods[0]
    if method == 'structure':
        keep = ' keepcollapsed=true' if keepcollapsed else \
            'keepcollapsed=false'
    
    else:
        keep = ''
    
    methodstr = f'{method}{keep}'
    
    if not colsSelect:
        from glass.prop.sql import cols_name
        
        cols_tbl = [f'{table}.{x}' for x in cols_name(
            db, table, sanitizeSpecialWords=None
        ) if x != geom]
    
    else:
        from glass.pys  import obj_to_lst
        
        cols_tbl = [f'{table}.{x}' for x in obj_to_lst(colsSelect) if x != geom]
    
    c = ", ".join(cols_tbl)
    w = "" if not whr else f" WHERE {whr}"
    
    q = (
        f"SELECT {c}, "
            f"CASE WHEN ST_IsValid({geom}) THEN {geom} "
            f"ELSE  ST_MakeValid({geom}, '{methodstr}') END "
        f"AS {geom} FROM {table}{w}"
        )
    
    if not out:
        return q
    
    ntbl = q_to_ntbl(db, out, q, api='psql')
    
    return ntbl


def rm_deadend(db: str, in_tbl: str, out_tbl: str) -> str:
    """
    Remove dead-end lines (lines with an end point not shared by any other line)
    from a PostGIS network.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    in_tbl : str
        Line table with ``gid`` and ``geom``.
    out_tbl : str
        Output table.

    Returns
    -------
    str
        ``out_tbl``.
    """
    
    from glass.prop.sql import cols_name, row_num
    from glass.sql.q    import q_to_ntbl
    from glass.sql.tbl  import rename_tbl
    
    # Sanitize In table
    cols = ", ".join([c for c in cols_name(
        db, in_tbl, sanitizeSpecialWords=True, api='psql'
    ) if c != 'geom' and c != 'gid'])
    
    _t = q_to_ntbl(db, "san_geom", (
        f"SELECT gid, {cols}, geom, "
        "ST_AsText(ST_StartPoint(geom)) AS pnt_start, "
        "ST_AsText(ST_EndPoint(geom)) AS pnt_end FROM ("
            f"SELECT gid, {cols}, (ST_Dump(geom)).geom AS geom "
            f"FROM {in_tbl}"
        ") AS foo"
    ))
    
    run_=1
    i = 1
    while run_:
        # Get Table with Points of lines to delete
        delpnt = q_to_ntbl(db, f"del_pnt_{str(i)}", (
            "SELECT ROW_NUMBER() OVER (ORDER BY txtgeom) AS idx, "
            "txtgeom FROM ("
                "SELECT txtgeom, COUNT(txtgeom) AS npnt FROM ("
                    "SELECT pnt_start AS txtgeom "
                    f"FROM {_t} UNION ALL "
                    "SELECT pnt_end AS txtgeom "
                    f"FROM {_t}"
                ") AS tbl GROUP BY txtgeom"
            ") AS delg WHERE npnt=1"
        ))
        
        npnt = row_num(db, delpnt, api='psql')
        
        if not npnt:
            run_ = None
            break
        
        # Get Lines without dead-end
        Q = (
            "SELECT mtbl.* "
            f"FROM {_t} AS mtbl LEFT JOIN {delpnt} AS st_tbl "
            "ON mtbl.pnt_start = st_tbl.txtgeom "
            f"LEFT JOIN {delpnt} AS end_tbl "
            "ON mtbl.pnt_end = end_tbl.txtgeom "
            "WHERE st_tbl.txtgeom IS NULL AND "
            "end_tbl.txtgeom IS NULL"
        )
        
        _t = q_to_ntbl(db, f"rows_{str(i)}", Q)
        
        i += 1
    
    rename_tbl(db, {_t : out_tbl})
    
    return out_tbl

