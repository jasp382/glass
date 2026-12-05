"""
Merge, combine and mosaic
"""

from __future__ import annotations

import os
import arcpy


def mosaic_to_raster(lrst: list[str], out: str, cell: float, method: str, refrst: str | None = None,
                     pixel_type: str = "8_BIT_UNSIGNED") -> str:
    """
    Mosaic rasters into a new raster (``MosaicToNewRaster``).

    Parameters
    ----------
    lrst : list of str
        Rasters.
    out : str
        Output raster.
    cell : float
        Cell size.
    method : str
        Mosaic method (``FIRST``, ``LAST``, ``MAXIMUM``...).
    refrst : str, optional
        Extent/snap raster.
    pixel_type : str, default "8_BIT_UNSIGNED"
        Pixel type.

    Returns
    -------
    str
        ``out``.
    """
    
    if refrst:
        arcpy.env.extent = refrst
        arcpy.env.snapRaster = refrst
    
    
    arcpy.MosaicToNewRaster_management(
        ";".join(lrst), os.path.dirname(out),
        os.path.basename(out),
        "", pixel_type, cell, "1",
        method, "FIRST"
    )
    
    if refrst:
        arcpy.env.extent = None
        arcpy.env.snapRaster = None
    
    return out

