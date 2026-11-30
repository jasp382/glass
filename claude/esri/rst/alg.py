"""
Raster calculator options
"""

from __future__ import annotations

import arcpy

def rstcalc(rasters: list[str], names: list[str], expression: str, output: str, template: str | None = None) -> tuple[str, object]:
    """
    Raster calculator (Spatial Analyst RasterCalculator).

    Parameters
    ----------
    rasters : list of str
        Input rasters.
    names : list of str
        Variable name of each raster in the expression.
    expression : str
        Expression.
    output : str
        Output raster.
    template : str, optional
        Raster used as extent and snap.

    Returns
    -------
    tuple
        (output path, ``arcpy.Raster`` object).
    """

    from arcpy.sa import RasterCalculator
    
    if template:
        arcpy.env.extent = template
        arcpy.env.snapRaster = template
    
    calcres = RasterCalculator(rasters, names, expression, "FirstOf", "FirstOf")
    calcres.save(output)
    
    if template:
        arcpy.env.extent = None
        arcpy.env.snapRaster = None
    
    return output, calcres


def floatRst_to_IntegerRst(inFolder: str, outFolder: str) -> None:
    """
    Convert every raster of a folder to integer.

    Parameters
    ----------
    inFolder : str
        Input folder.
    outFolder : str
        Output folder.
    """
    
    import os
    from glass.esri.rd.rst import rst_to_lyr
    
    arcpy.env.workspace = inFolder
    
    rasters = arcpy.ListRasters()
    
    for rst in rasters:
        rst_to_lyr(os.path.join(inFolder, rst))
        
        rstcalc(
            f'Int("{os.path.splitext(rst)[0]}")',
            os.path.join(outFolder, rst),
            template=os.path.join(inFolder, rst)
        )


def set_null(rst: str, val: int | float, orst: str, refrst: str | None = None, operator: str = '=') -> tuple[str, object]:
    """
    Set to NoData the cells that satisfy a condition on their value
    (``SetNull``).

    Parameters
    ----------
    rst : str
        Input raster.
    val : int or float
        Value.
    orst : str
        Output raster.
    refrst : str, optional
        Extent/snap raster.
    operator : str, default '='
        Comparison operator.

    Returns
    -------
    tuple
        (output path, ``arcpy.Raster`` object).
    """

    from arcpy.sa import SetNull


    if refrst:
        arcpy.env.extent     = refrst
        arcpy.env.snapRaster = refrst
    
    snres = SetNull(rst, rst, f"VALUE {operator} {val}")
    snres.save(orst)

    if refrst:
        arcpy.env.extent = None
        arcpy.env.snapRaster = None
    
    return orst, snres


def is_null(rst: str, orst: str, refrst: str | None = None) -> tuple[str, object]:
    """
    Raster with 1 where the input is NoData and 0 elsewhere (``IsNull``).

    Parameters
    ----------
    rst : str
        Input raster.
    orst : str
        Output raster.
    refrst : str, optional
        Extent/snap raster.

    Returns
    -------
    tuple
        (output path, ``arcpy.Raster`` object).
    """

    from arcpy.sa import IsNull

    if refrst:
        arcpy.env.extent     = refrst
        arcpy.env.snapRaster = refrst
    
    snres = IsNull(rst)
    snres.save(orst)
    

    if refrst:
        arcpy.env.extent = None
        arcpy.env.snapRaster = None
    
    return orst, snres

