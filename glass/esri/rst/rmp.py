"""
Resample stuff
"""

from __future__ import annotations

import os
import arcpy


def warp_rst(rst: str, outrst: str, srcpnt: str, tgpnt: str, rst_format: str = '.tif') -> str:
    """
    Georeference rasters by control points (``Warp``); with a folder, every
    raster is warped.

    Parameters
    ----------
    rst : str
        Raster or folder.
    outrst : str
        Output raster or folder.
    srcpnt : str
        Source points (``"'x y';'x y'"``).
    tgpnt : str
        Target points.
    rst_format : str, default '.tif'
        Extension of the rasters.

    Returns
    -------
    str
        ``outrst``.
    """

    rst_format = '.tif' if not rst_format else rst_format

    if os.path.isdir(rst):
        from glass.pys.oss import lst_ff

        rsts = lst_ff(rst, file_format=rst_format)
    
    else:
        from glass.pys import obj_to_lst

        rsts = obj_to_lst(rst)
    
    if os.path.isdir(outrst):
        outrsts = [os.path.join(
            outrst, f'warp_{os.path.basename(r)}'
        ) for r in rsts]
    
    else:
        if type(outrst) != list:
            if len(rsts) > 1:
                outrsts = [os.path.join(
                    os.path.dirname(outrst), f'warp_{os.path.basename(r)}'
                ) for r in rsts]
            
            else:
                outrsts = [outrst]
        
        else:
            outrsts = outrst
    
    for r in range(len(rsts)):
        arcpy.Warp_management(
            rsts[r], srcpnt, tgpnt, outrsts[r], "POLYORDER1", "BILINEAR"
        )

    return outrst
