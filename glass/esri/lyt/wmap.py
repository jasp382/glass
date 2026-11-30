"""
Methods to write maps
"""

from __future__ import annotations

import arcpy


def write_map(lytobj: object, outmap: str, dpi: int | None = None) -> str:
    """
    Export a layout to PDF or image (by extension).

    Parameters
    ----------
    lytobj : arcpy.mp.Layout
        Layout.
    outmap : str
        Output file.
    dpi : int, optional
        Resolution.

    Returns
    -------
    str
        ``outmap``.
    """

    from glass.pys.oss import fprop

    ff = fprop(outmap, 'ff')

    dpi = 500 if not dpi else dpi if type(dpi) == int else 500

    if ff == '.pdf':
        lytobj.exportToPDF(outmap, resolution=dpi)
    
    else:
        lytobj.exportToJPEG(outmap, resolution=dpi)
    
    return outmap

