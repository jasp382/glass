"""
Read files
"""

from __future__ import annotations


import arcpy


def shp_to_lyr(shp: str, lyrname: str | None = None) -> object:
    """
    Create a feature layer (``MakeFeatureLayer``).

    Parameters
    ----------
    shp : str
        Feature class.
    lyrname : str, optional
        Layer name.

    Returns
    -------
    object
        ArcPy result (layer).
    """

    from glass.pys.oss import fprop

    n = fprop(shp, 'fn') if not lyrname or \
        type(lyrname) != str else lyrname

    lyr = arcpy.MakeFeatureLayer_management(shp, n)

    return lyr
