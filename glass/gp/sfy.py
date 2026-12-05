"""
Geometry simplification
"""

from __future__ import annotations

def geom_simplification(db: str, tbl: str, selcols: str | list[str], geomc: str, simplifcationfactor: float, out: str) -> str:
    """
    Simplify PostGIS geometries preserving topology
    (``ST_SimplifyPreserveTopology``).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    tbl : str
        Table or SELECT query.
    selcols : str or list of str
        Columns to keep.
    geomc : str
        Geometry column.
    simplifcationfactor : float
        Tolerance.
    out : str
        Output table.

    Returns
    -------
    str
        ``out``.
    """

    from glass.sql.q import exec_write_q
    from glass.pys   import obj_to_lst

    selcols = obj_to_lst(selcols)

    t = tbl if tbl.startswith("SELECT") else f"SELECT * FROM {tbl}"
    c = ", ".join(selcols)

    QS = [(
        f"CREATE TABLE {out} AS "
        f"SELECT {c}, ST_SimplifyPreserveTopology("
            f"{geomc}, {str(simplifcationfactor)}) AS {geomc} "
        f"FROM ({t}) AS foo"
    ), (
        f"CREATE INDEX {out}_{geomc}_dist "
        f"ON {out} USING gist({geomc})"
    )]

    exec_write_q(db, QS, api='psql')

    return out
