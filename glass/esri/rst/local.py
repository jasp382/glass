"""
Local Tools
"""

from __future__ import annotations

import arcpy


def combine_rst(rsts: list[str], orst: str, ref: str | None = None) -> tuple[str, object]:
    """
    Combine rasters: one value per unique combination (``Combine``).

    Parameters
    ----------
    rsts : list of str
        Rasters.
    orst : str
        Output raster.
    ref : str, optional
        Extent/snap raster.

    Returns
    -------
    tuple
        (output path, ``arcpy.Raster`` object).
    """

    from arcpy.sa import Combine

    if ref: 
        arcpy.env.extent = ref
        arcpy.env.snapRaster = ref

    ocmb = Combine(rsts)

    ocmb.save(orst)

    if ref:
        arcpy.env.extent = None
        arcpy.env.snapRaster = None

    return orst, ocmb




def lookup(inrst: str, col: str, outrst: str, ref: str) -> tuple[str, object]:
    """
    Raster with the values of an attribute-table field (``Lookup``).

    Parameters
    ----------
    inrst : str
        Input raster.
    col : str
        Field.
    outrst : str
        Output raster.
    ref : str
        Extent/snap raster.

    Returns
    -------
    tuple
        (output path, ``arcpy.Raster`` object).
    """

    from arcpy.sa import Lookup

    arcpy.env.extent = ref
    arcpy.env.snapRaster = ref

    orst = Lookup(inrst, col)

    orst.save(outrst)

    arcpy.env.extent = None
    arcpy.env.snapRaster = None

    return outrst, orst

