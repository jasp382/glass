"""
Produce Matrices from Data
"""

from __future__ import annotations

def tbl_to_area_mtx(db: str, tbl: str, cola: str, colb: str, result: str) -> str:
    """
    Cross-tabulate in PostGIS the area (km²) of the polygons by the classes of
    two columns (``crosstab``).

    Parameters
    ----------
    db : str
        PostgreSQL database (with ``tablefunc``).
    tbl : str
        Table with column ``geom``.
    cola : str
        Column for the rows.
    colb : str
        Column for the columns.
    result : str
        Output table.

    Returns
    -------
    str
        ``result``.
    """

    from glass.sql.q import q_to_obj, q_to_ntbl

    ref_val = q_to_obj(db, (
        "SELECT fcol FROM ("
            "SELECT CAST({map1_cls} AS text) AS fcol FROM {tbl} "
            "GROUP BY {map1_cls} "
            "UNION ALL "
            "SELECT CAST({map2_cls} AS text) AS fcol FROM {tbl} "
            "GROUP BY {map2_cls}"
        ") AS foo GROUP BY fcol ORDER BY fcol"
    ).format(
        tbl = tbl, map1_cls = cola, map2_cls = colb,
    ), db_api='psql').fcol.tolist()

    mtx_tbl = q_to_ntbl(db, result, (
        "SELECT * FROM crosstab('"
            "SELECT CASE "
                "WHEN foo.{map1_cls} IS NOT NULL "
                "THEN foo.{map1_cls} ELSE jtbl.flyr "
            "END AS lulc1_cls, CASE "
                "WHEN foo.{map2_cls} IS NOT NULL "
                "THEN foo.{map2_cls} ELSE jtbl.slyr "
            "END AS lulc2_cls, CASE "
                "WHEN foo.garea IS NOT NULL "
                "THEN round(CAST(foo.garea / 1000000 AS numeric)"
                ", 3) ELSE 0 "
            "END AS garea FROM ("
                "SELECT CAST({map1_cls} AS text) AS {map1_cls}, "
                "CAST({map2_cls} AS text) AS {map2_cls}, "
                "SUM(ST_Area(geom)) AS garea "
                "FROM {tbl} GROUP BY {map1_cls}, {map2_cls}"
            ") AS foo FULL JOIN ("
                "SELECT f.flyr, s.slyr FROM ("
                    "SELECT CAST({map1_cls} AS text) AS flyr "
                    "FROM {tbl} GROUP BY {map1_cls}"
                ") AS f, ("
                    "SELECT CAST({map2_cls} AS text) AS slyr "
                    "FROM {tbl} GROUP BY {map2_cls}"
                ") AS s"
            ") AS jtbl "
            "ON foo.{map1_cls} = jtbl.flyr AND "
            "foo.{map2_cls} = jtbl.slyr "
            "ORDER BY 1,2"
        "') AS ct("
            "lulc_cls text, {crossCols}"
        ")"
    ).format(
        crossCols = ", ".join([
            f"cls_{c} numeric" for c in ref_val
        ]), tbl = tbl,
        map1_cls = cola, map2_cls = colb
    ), api='psql')

    return mtx_tbl

