"""
Read data with ArcGIS (``arcpy``).
"""

from __future__ import annotations


import arcpy


def dbf_to_view(dbf: str, viewn: str | None = None) -> str:
    """
    Create a table view from a table (``MakeTableView``).

    Parameters
    ----------
    dbf : str
        Table.
    viewn : str, optional
        View name.

    Returns
    -------
    str
        View name.
    """

    from glass.pys.oss import fprop

    n = fprop(dbf, 'fn') if not viewn or \
        type(viewn) != str else viewn
    
    view = arcpy.MakeTableView_management(dbf, n)

    return n

