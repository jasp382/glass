"""
Raster tools using ArcGIS (``arcpy``).
"""

from __future__ import annotations


import arcpy

def composite_bands(bands: list[str], orst: str) -> str:
    """
    Stack rasters into a multi-band raster (``CompositeBands``).

    Parameters
    ----------
    bands : list of str
        Band rasters.
    orst : str
        Output raster.

    Returns
    -------
    str
        ``orst``.
    """

    bstr = ";".join(bands)

    arcpy.CompositeBands_management(bstr, orst)

    return orst

