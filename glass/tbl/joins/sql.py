"""
Spatial joins in PostGIS.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd
    import pandas as pd





def join_by_intersect(db: str, tbl_a: str, tbl_b: str, id_a: str, geom_a: str, geom_b: str,
                      otbl: str | None = None, cols_a: dict[str, str] | None = None,
                      cols_b: dict[str, str] | None = None, whr_a: str | None = None,
                      forcegeoma: bool | None = None) -> str | pd.DataFrame | gpd.GeoDataFrame:
    """
    Join each feature of A to the feature of B that covers the largest share of
    its area.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    tbl_a : str
        Table A.
    tbl_b : str
        Table B.
    id_a : str
        Id column of A.
    geom_a : str
        Geometry column of A.
    geom_b : str
        Geometry column of B.
    otbl : str, optional
        Output table; the result is returned as a DataFrame if omitted.
    cols_a : dict of {str: str}, optional
        Output name -> expression for columns of A (prefix ``ta.``); all columns
        if neither ``cols_a`` nor ``cols_b`` is given.
    cols_b : dict of {str: str}, optional
        Output name -> expression for columns of B (prefix ``tb.``).
    whr_a : str, optional
        SQL condition on A.
    forcegeoma : bool, optional
        Repair invalid geometries of A (``ST_MakeValid``) first.

    Returns
    -------
    str, pandas.DataFrame or geopandas.GeoDataFrame
        ``otbl``, or the result.

    Notes
    -----
    When two features of B cover the same share of a feature of A, both are
    kept.
    """

    from glass.sql.q import q_to_ntbl, q_to_obj
    from glass.prop.sql import cols_name

    if forcegeoma:
        ta_cols = cols_name(db, tbl_a)

        ta_cols.remove(geom_a)

        tacols_str = ", ".join([f"{tbl_a}.{c}" for c in ta_cols])

    if not cols_a and not cols_b:
        cols = 'foo.*'
        a_cols, b_cols = 'ta.*', 'tb.*'
    
    else:
        _cols = []

        if cols_a:
            _cols.extend(list(cols_a.keys()))

            a_cols = ", ".join([
                f"{cols_a[k]} AS {k}" for k in cols_a
            ])
        
        else:
            a_cols = ''
        
        if cols_b:
            _cols.extend(list(cols_b.keys()))

            b_cols = ", ".join([
                f"{cols_b[k]} AS {k}" for k in cols_b
            ])

            if a_cols:
                b_cols = ", " + b_cols
        
        else:
            b_cols = ''
    
        cols = ", ".join([f"foo.{c}" for c in _cols])

    whr_a = "" if not whr_a else f"{whr_a} AND "

    tbl_a = tbl_a if not forcegeoma else (
        f"(SELECT {tacols_str}, CASE "
        f"WHEN ST_IsValid({geom_a}) THEN {geom_a} "
        f"ELSE ST_MakeValid({geom_a}) END AS {geom_a} "
        f"FROM {tbl_a})"
    )

    calc_area = (
        f"ST_Area(ST_Intersection(ta.{geom_a}, tb.{geom_b})) / "
        f"ST_Area(ta.{geom_a}) * 100"
    )

    rn = (
        f"ROW_NUMBER() OVER (PARTITION BY {id_a} "
        f"ORDER BY {id_a}) AS idorder"
    )

    q = (
        f"SELECT {cols} FROM ("
            f"SELECT {a_cols}{b_cols}, "
            f"{calc_area} AS fa_area, "
            f"MAX({calc_area}) OVER(PARTITION BY "
                f"ta.{id_a} ORDER BY ta.{id_a}) AS maxarea "
            f"FROM {tbl_a} AS ta, {tbl_b} AS tb "
            f"WHERE {whr_a}"
            f"ST_Intersects(ta.geom, tb.geom) IS TRUE "
            f"ORDER BY ta.{id_a}"
        ") AS foo "
        "WHERE fa_area = maxarea "
    )

    # e possivel um poligono A intersectar-se 
    # com dois poligonos B. Estes dois poligonos
    # podem ocupar a mesma area do poligono A
    # Assim, o valor maximo e igual

    if otbl:
        _out = q_to_ntbl(db, otbl, q)
    
    else:
        if not cols_a or geom_a in cols_a:
            _out = q_to_obj(db, q, geomCol=geom_a)
        
        else:
            _out = q_to_obj(db, q)
    
    return _out

