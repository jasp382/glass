"""
Break Operations using SQL Sintax
"""

from __future__ import annotations

def split_lines_on_pnt(db: str, inTbl: str, pntTbl: str, outTbl: str, idlnhPnt: str, lnhid: str) -> str:
    """
    Split PostGIS lines at the points related to them (``ST_Split``).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    inTbl : str
        Line table.
    pntTbl : str
        Point table.
    outTbl : str
        Output table.
    idlnhPnt : str
        Column of the points with the line id.
    lnhid : str
        Line id column.

    Returns
    -------
    str
        ``outTbl``.
    """
    
    from glass.prop.sql import cols_name
    from glass.sql.q    import q_to_ntbl
    
    # Get cols of lnhTbl
    cols = ", ".join([c for c in cols_name(
        db, inTbl, sanitizeSpecialWords=True, api='psql'
    ) if c != 'geom' and c != idlnhPnt])
    
    # Force MultiLineString to LineString
    sanQ = (
        f"SELECT {lnhid}, {cols}, (ST_Dump(geom)).geom AS geom "
        f"FROM {inTbl}) AS mtbl"
    )
    
    # Split Query
    Q = (
        f"SELECT {lnhid}, {cols}, (ST_Dump(geom)).geom AS geom FROM ("
            f"SELECT mtbl.{lnhid}, {cols}, "
            f"CASE "
                f"WHEN jtbl.{idlnhPnt} IS NULL THEN mtbl.geom "
                "ELSE ST_Split(mtbl.geom, jtbl.geom) "
            "END AS geom "
            f"FROM {sanQ} LEFT JOIN ("
                f"SELECT {idlnhPnt}, ST_Collect(geom) AS geom "
                f"FROM {pntTbl} "
                f"GROUP BY {idlnhPnt}"
            f") AS jtbl on mtbl.{lnhid} = jtbl.{idlnhPnt}"
        ") AS foo"
    )
    
    # Produce new table and return it
    return q_to_ntbl(db, outTbl, Q)

