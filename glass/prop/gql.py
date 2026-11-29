"""
Geometric properties of PostGIS tables.
"""

from __future__ import annotations

def tbl_ext(db: str, table: str, geomCol: str) -> list[float]:
    """
    Return the extent of the geometries of a PostGIS table.

    Parameters
    ----------
    db : str
        Database name.
    table : str
        Table name.
    geomCol : str
        Geometry column.

    Returns
    -------
    list of float
        ``[left, right, bottom, top]``, the same order as
        :func:`glass.prop.ext.get_ext`.
    """
    
    from glass.sql.q import q_to_obj
    
    q = (
        "SELECT MIN(ST_X(pnt_geom)) AS eleft, MAX(ST_X(pnt_geom)) AS eright, "
        "MIN(ST_Y(pnt_geom)) AS bottom, MAX(ST_Y(pnt_geom)) AS top "
        "FROM ("
            f"SELECT (ST_DumpPoints({geomCol})).geom AS pnt_geom "
            f"FROM {table}"
        ") AS foo"
    )
    
    ext = q_to_obj(db, q, db_api='psql').to_dict(orient='index')[0]
    
    return [
        ext['eleft'], ext['eright'], ext['bottom'], ext['top']
    ]


def tbl_geomtype(db: str, table: str, geomCol: str = 'geom') -> int:
    """
    Count the distinct geometry types in a PostGIS table (after ``ST_Dump``).

    Parameters
    ----------
    db : str
        Database name.
    table : str
        Table name.
    geomCol : str, default 'geom'
        Geometry column.

    Returns
    -------
    int
        Number of distinct geometry types (e.g. 1 if all are polygons).
    """
    
    from glass.sql.q import q_to_obj
    
    return int(q_to_obj(db, (
        "SELECT COUNT(*) AS row_count FROM ("
            f"SELECT ST_GeometryType((ST_Dump({geomCol})).geom) AS cnt_geom "
            f"FROM {table} "
            f"GROUP BY ST_GeometryType((ST_Dump({geomCol})).geom)"
        ") AS foo"
    ), db_api='psql').iloc[0].row_count)


def select_main_geom_type(db: str, table: str, outbl: str, geomCol: str = 'geom') -> str:
    """
    Create a table with only the rows of the most frequent geometry type.

    Multi-part geometries are split with ``ST_Dump`` first.

    Parameters
    ----------
    db : str
        Database name.
    table : str
        Input table with mixed geometry types.
    outbl : str
        Output table.
    geomCol : str, default 'geom'
        Geometry column.

    Returns
    -------
    str
        ``outbl``.
    """
    
    from glass.sql.q import q_to_ntbl
    from glass.prop.sql import cols_name
    
    COLS = [x for x in cols_name(
        db, table, sanitizeSpecialWords=None
    ) if x != geomCol]
    cols = ", ".join(COLS)
    
    Q = (
        f"SELECT {cols}, {geomCol} FROM ("
            "SELECT *, MAX(jtbl.geom_cont) OVER (PARTITION BY "
            "jtbl.tst) AS max_cnt FROM ("
                f"SELECT {cols}, (ST_Dump({geomCol})).geom AS {geomCol}, "
                f"ST_GeometryType((ST_Dump({geomCol})).geom) AS geom_type "
                f"FROM {table}"
            ") AS foo INNER JOIN ("
                f"SELECT ST_GeometryType((ST_Dump({geomCol})).geom) AS gt, "
                f"COUNT(ST_GeometryType((ST_Dump({geomCol})).geom)) AS geom_cont, "
                "1 AS tst "
                f"FROM {table} "
                f"GROUP BY ST_GeometryType((ST_Dump({geomCol})).geom)"
            ") AS jtbl ON foo.geom_type = jtbl.gt"
        ") AS foo WHERE geom_cont = max_cnt"
    )
    
    return q_to_ntbl(db, outbl, Q, api='psql')


def check_endpoint_ispoint(db: str, lnhTable: str, pntTable: str, outTable: str,
                           nodeStart: str, nodeEnd: str, pointId: str,
                           pntGeom: str = 'geom') -> str:
    """
    Check whether the start and end points of lines coincide with points of
    another table.

    Coordinates are compared rounded to 4 decimal places.

    Parameters
    ----------
    db : str
        Database name.
    lnhTable : str
        Table with the lines; must have start and end point geometry columns.
    pntTable : str
        Table with the points.
    outTable : str
        Output table: line columns plus ``start_isstop``/``end_isstop`` (0/1)
        and ``start_id``/``end_id`` (matching point ids).
    nodeStart : str
        Column with the start point geometry.
    nodeEnd : str
        Column with the end point geometry.
    pointId : str
        Id column of ``pntTable``.
    pntGeom : str, default 'geom'
        Geometry column of ``pntTable``.

    Returns
    -------
    str
        ``outTable``.
    """
    
    from glass.sql.q import q_to_ntbl
    from glass.prop.sql import cols_name
    
    tCols = [x for x in cols_name(
        db, lnhTable) if x != nodeStart and x != nodeEnd
    ]
    
    return q_to_ntbl(db, outTable, (
        "SELECT * FROM ("
            "SELECT {fooCols}, foo.{stPnt}, foo.{endPnt}, "
            "CASE "
                "WHEN start_tbl.start_x IS NOT NULL THEN 1 ELSE 0 "
            "END AS start_isstop, "
            "CASE "
                "WHEN end_tbl.end_x IS NOT NULL THEN 1 ELSE 0 "
            "END AS end_isstop, start_tbl.start_id, end_tbl.end_id "
            "FROM ("
                "SELECT *, "
                "CAST(((round(CAST(ST_X({stPnt}) AS numeric), 4)) * 10000) "
                    "AS integer) AS start_x, "
                "CAST(((round(CAST(ST_Y({stPnt}) AS numeric), 4)) * 10000) "
                    "AS integer) AS start_y, "
                "CAST(((round(CAST(ST_X({endPnt}) AS numeric), 4)) * 10000) "
                    "AS integer) AS end_x, "
                "CAST(((round(CAST(ST_Y({endPnt}) AS numeric), 4)) * 10000) "
                    "AS integer) AS end_y "
                "FROM {lnhT}"
            ") AS foo "
            "LEFT JOIN ("
                "SELECT CAST(((round(CAST(ST_X({pntG}) AS numeric), 4)) "
                    "* 10000) AS integer) AS start_x, "
                "CAST(((round(CAST(ST_Y({pntG}) AS numeric), 4)) "
                    "* 10000) AS integer) AS start_y, "
                "{pntid} AS start_id FROM {pntT}"
            ") AS start_tbl "
            "ON foo.start_x = start_tbl.start_x AND "
            "foo.start_y = start_tbl.start_y "
            "LEFT JOIN ("
                "SELECT CAST(((round(CAST(ST_X({pntG}) AS numeric), 4)) "
                    "* 10000) AS integer) AS end_x, "
                "CAST(((round(CAST(ST_Y({pntG}) AS numeric), 4)) "
                    "* 10000) as integer) AS end_y, "
                "{pntid} AS end_id FROM {pntT}"
            ") AS end_tbl "
            "ON foo.end_x = end_tbl.end_x AND foo.end_y = end_tbl.end_y"
        ") AS foo2 "
        "GROUP BY {cols}, {stPnt}, {endPnt}, start_isstop, end_isstop, "
        "start_id, end_id"
    ).format(
        fooCols = ", ".join([f"foo.{c}" for c in tCols]),
        stPnt = nodeStart, endPnt = nodeEnd, lnhT = lnhTable,
        pntT = pntTable, pntG = pntGeom,
        cols = ", ".join(tCols), pntid=pointId
    ), api='psql')

