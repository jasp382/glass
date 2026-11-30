"""
Data to File using arcpy
"""

from __future__ import annotations

import arcpy

def tbl_to_tbl(inTable: str, outTable: str) -> str:
    """
    Copy a table to a file (``TableToTable``).

    Parameters
    ----------
    inTable : str
        Input.
    outTable : str
        Output.

    Returns
    -------
    str
        ``outTable``.
    """
    
    import os
    
    arcpy.TableToTable_conversion(
        in_rows=inTable,
        out_path=os.path.dirname(outTable),
        out_name=os.path.basename(outTable), 
        where_clause="", 
        field_mapping="", 
        config_keyword=""
    )
    
    return outTable



def obj_to_rst(obj: object, out: str, lower_left: object, cellsize: float, ndval: int | float) -> str:
    """
    Write a NumPy array to a raster (``NumPyArrayToRaster``).

    Parameters
    ----------
    obj : numpy.ndarray
        Array.
    out : str
        Output raster.
    lower_left : arcpy.Point
        Lower-left corner.
    cellsize : float
        Cell size.
    ndval : int or float
        NoData.

    Returns
    -------
    str
        ``out``.
    """


    nrst = arcpy.NumPyArrayToRaster(
        obj, lower_left, cellsize,
        value_to_nodata=ndval
    )

    nrst.save(out)

    return out

