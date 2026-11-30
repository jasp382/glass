"""
Raster rotation related
"""

from __future__ import annotations

from osgeo import gdal


def rst_rotation(inFolder: str, template: str, outFolder: str, img_format: str = '.tif') -> str:
    """
    Flip each raster of a folder vertically (rows in reverse order).

    Parameters
    ----------
    inFolder : str
        Input folder.
    template : str
        Unused.
    outFolder : str
        Output folder.
    img_format : str, default '.tif'
        Extension of the rasters.

    Returns
    -------
    str
        ``outFolder``.
    """
    
    import os
    from glass.pys.oss  import lst_ff
    from glass.rd.rsrc  import imgsrc_to_num
    from glass.prop.img import get_nd, rst_epsg
    from glass.wt.rst   import obj_to_rst
    
    rasters = lst_ff(inFolder, file_format=img_format)
    
    for rst in rasters:
        src = gdal.Open(rst, gdal.GA_ReadOnly)
        a   = imgsrc_to_num(src)
        nd  = get_nd(src)
        
        obj_to_rst(a[::-1],
            os.path.join(outFolder, os.path.basename(rst)),
            src.GetGeoTransform(), rst_epsg(src), noData=nd
        )
    
    return outFolder

