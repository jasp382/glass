"""
Spatial Analyst - Extraction tools
"""

from __future__ import annotations

import arcpy


def rstval_to_pnt(rst: str | list[str], pnt: str) -> None:
    """
    Add raster values (bilinear) to the attribute table of points
    (``ExtractMultiValuesToPoints``).

    Parameters
    ----------
    rst : str or list
        Raster(s).
    pnt : str
        Point feature class (changed in place).
    """
    
    arcpy.sa.ExtractMultiValuesToPoints(pnt, rst, "BILINEAR")

