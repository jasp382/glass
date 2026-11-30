"""
Segmentation of Tables with geometries
"""

from __future__ import annotations

def geomseg_to_newtbl(db: str, tbl: str, pk: str, geom: str, geomtype: str, epsg: int, otbl: str,
                      cols: str | list[str] | None = None, subdivide_factor: int = 10) -> str:
    """
    Subdivide geometries into smaller parts (``ST_Subdivide``) and store them in
    a new PostGIS table.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    tbl : str
        Input table.
    pk : str
        Id column (kept as reference).
    geom : str
        Geometry column.
    geomtype : str
        Geometry type of the output column.
    epsg : int
        EPSG code.
    otbl : str
        Output table.
    cols : str or list of str, optional
        Columns to keep.
    subdivide_factor : int, default 10
        Maximum number of vertices per part.

    Returns
    -------
    str
        ``otbl``.
    """

    from glass.sql.q import exec_write_q

    ctcols = "" if not cols else ", ".join([
        f"{c} {cols[c]}" for c in cols
    ]) + ", "

    selcols = "" if not cols else \
        ", ".join(list(cols.keys())) + ", "

    qs = [(
        f"CREATE TABLE {otbl} ("
            "sid uuid PRIMARY KEY, "
            f"{pk} integer REFERENCES {tbl}({pk}), "
            f"{ctcols}"
            f"geom geometry({geomtype}, {epsg})"
        ")"
    ), (
        f"CREATE INDEX {otbl}_geom_idx "
        f"ON {otbl} USING gist(geom)"
    ), (
        "CREATE EXTENSION IF NOT EXISTS "
        "\"uuid-ossp\""
    ), (
        f"INSERT INTO {otbl} "
        f"SELECT uuid_generate_v4(), {pk}, "
        f"{selcols}"
        f"ST_Subdivide({geom}, {subdivide_factor}) "
        f"FROM {tbl}"
    )]

    exec_write_q(db , qs, api='psql')

    return otbl

