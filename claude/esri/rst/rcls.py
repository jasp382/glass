"""
Manage data values in a Raster
"""

from __future__ import annotations

import arcpy


def rcls_rst(rst: str, fld: str, rules: list, out: str, ref: str, isrange: bool | None = None) -> tuple[str, object]:
    """
    Reclassify a raster (``Reclassify``; NoData for unmatched values).

    Parameters
    ----------
    rst : str
        Input raster.
    fld : str
        Field ('Value').
    rules : list
        [[old, new], ...] or [[min, max, new], ...] with isrange.
    out : str
        Output raster.
    ref : str
        Extent/snap raster.
    isrange : bool, optional
        Rules are ranges.

    Returns
    -------
    tuple
        (output path, ``arcpy.Raster`` object).
    """
    
    from arcpy.sa import Reclassify, RemapValue, RemapRange
    
    arcpy.env.extent = ref
    arcpy.env.snapRaster = ref

    remap = RemapValue(rules) if not isrange else \
        RemapRange(rules)
    
    orcls = Reclassify(rst, fld, remap, "NODATA")

    orcls.save(out)
    
    arcpy.env.extent = None
    arcpy.env.snapRaster = None
    
    return out, orcls


def rcls_folderRaster(rstFolder: str, rules: list, out: str) -> str:
    """
    Reclassify every raster of a folder with the same rules.

    Parameters
    ----------
    rstFolder : str
        Raster folder.
    rules : list
        Reclassification rules.
    out : str
        Output folder.

    Returns
    -------
    str
        out.
    """
    
    import os
    
    arcpy.env.workspace = rstFolder
    
    rasters = arcpy.ListRasters()
    
    for raster in rasters:
        rcls_rst(
            os.path.join(rstFolder, raster), "Value", rules,
            os.path.join(out, raster), template=raster
        )
    
    return out




