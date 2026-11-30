"""
OGR Overlay with SpatialLite
"""

from __future__ import annotations

def intersect_point_with_polygon(sqDB: str, pntTbl: str, pntGeom: str, polyTbl: str, polyGeom: str, outTbl: str,
                                 pntSelect: str | list[str] | None = None, polySelect: str | list[str] | None = None,
                                 pntQuery: str | None = None, polyQuery: str | None = None,
                                 outTblIsFile: bool | None = None) -> None:
    """
    Join points to the polygons that contain them (SpatiaLite, ``ST_Within``).

    Parameters
    ----------
    sqDB : str
        SQLite file.
    pntTbl : str
        Point table.
    pntGeom : str
        Point geometry column.
    polyTbl : str
        Polygon table.
    polyGeom : str
        Polygon geometry column.
    outTbl : str
        Output table or file.
    pntSelect : str or list of str, optional
        Point columns.
    polySelect : str or list of str, optional
        Polygon columns.
    pntQuery : str, optional
        Condition on the points.
    polyQuery : str, optional
        Condition on the polygons.
    outTblIsFile : bool, optional
        ``outTbl`` is a file.

    Raises
    ------
    ValueError
        If no columns are selected.
    """
    
    if not pntSelect and not polySelect:
        raise ValueError("You have to select something")
    
    pnt_tq  = pntTbl if not pntQuery else pntQuery
    poly_tq = polyTbl if not polyQuery else polyQuery

    col_pnt = pntSelect if pntSelect else ""
    col_ply = polySelect if polySelect and not pntSelect else \
        ", " + polySelect if polySelect and pntSelect else ""
    
    sql = (
        f"SELECT {col_pnt}{col_ply} FROM {pnt_tq} "
        f"INNER JOIN {poly_tq} ON "
        f"ST_Within({pntTbl}.{pntGeom}, {polyTbl}.{polyGeom})"
    )
    
    if outTblIsFile:
        from glass.dtt.filter import sel_by_attr
        
        sel_by_attr(sqDB, sql, outTbl, api_gis='ogr')
    
    else:
        from glass.sql.q import q_to_ntbl
        
        q_to_ntbl(sqDB, outTbl, sql, api='ogr2ogr')


def disjoint_polygons_rel_points(sqBD: str, pntTbl: str, pntGeom: str, polyTbl: str, polyGeom: str, outTbl: str,
                                 polySelect: str | list[str] | None = None, pntQuery: str | None = None,
                                 polyQuery: str | None = None, outTblIsFile: bool | None = None) -> None:
    """
    Polygons that contain none of the points (SpatiaLite).

    Parameters
    ----------
    sqBD : str
        SQLite file.
    pntTbl : str
        Point table.
    pntGeom : str
        Point geometry column.
    polyTbl : str
        Polygon table.
    polyGeom : str
        Polygon geometry column.
    outTbl : str
        Output table or file.
    polySelect : str or list of str, optional
        Polygon columns.
    pntQuery : str, optional
        Condition on the points.
    polyQuery : str, optional
        Condition on the polygons.
    outTblIsFile : bool, optional
        ``outTbl`` is a file.

    Raises
    ------
    ValueError
        If no columns are selected.
    """
    
    if not polySelect:
        raise ValueError("Man, select something!")
    

    selcols ="*" if not polySelect else polySelect
    ply_tbl = polyTbl if not polyQuery else polyQuery
    pnt_tbl = pntTbl if not pntQuery else pntQuery,
    
    sql = (
        f"SELECT {selcols} FROM {ply_tbl} WHERE ("
        f"{polyTbl}.{polyGeom} not in ("
            f"SELECT {polyTbl}.{polyGeom} FROM {pnt_tbl} "
            f"INNER JOIN {ply_tbl} ON "
            f"ST_Within({pntTbl}.{pntGeom}, {polyTbl}.{polyGeom})"
        "))"
    )
    
    if outTblIsFile:
        from glass.dtt.filter import sel_by_attr
        
        sel_by_attr(sqBD, sql, outTbl, api_gis='ogr')
    
    else:
        from glass.sql.q import q_to_ntbl
        
        q_to_ntbl(sqBD, outTbl, sql, api='ogr2ogr')

