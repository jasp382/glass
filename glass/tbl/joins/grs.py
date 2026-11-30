"""
Join Tables using GRASS GIS tools
"""

from __future__ import annotations


def join_table(shp: str, jshp: str, shpid: str, joinfk: str) -> str:
    """
    Join a table to the attribute table of a GRASS GIS vector (``v.db.join``).

    Parameters
    ----------
    shp : str
        GRASS vector.
    jshp : str
        Table to join.
    shpid : str
        Key column of the vector.
    joinfk : str
        Key column of the joined table.

    Returns
    -------
    str
        ``shp``.
    """
    
    from glass.pys import execmd
    
    rcmd = execmd((
        f"v.db.join map={shp} column={shpid} "
        f"other_table={jshp} other_column={joinfk}"
    ))

    return shp

