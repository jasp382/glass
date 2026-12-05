"""
Read Raster Data using ARCGIS PRO
"""

from __future__ import annotations

import numpy as np
import arcpy


def rst_to_array(r: str, flatten: bool | None = None, with_nodata: bool = True) -> np.ndarray:
    """
    Read a raster into a NumPy array.

    Parameters
    ----------
    r : str
        Raster.
    flatten : bool, optional
        Return a 1D array.
    with_nodata : bool, default True
        Keep NoData cells (otherwise they are removed, flattening the array).

    Returns
    -------
    numpy.ndarray
        Values.
    """
    
    img_array = arcpy.RasterToNumPyArray(r)

    if not with_nodata:
        rst = arcpy.Raster(r)
        nd = rst.noDataValue

        whr = np.where(img_array==nd)
    else:
        nd, whr = None, None
    
    if not flatten and with_nodata:
        return img_array
    
    elif flatten and with_nodata:
        return img_array.flatten()
    
    elif flatten and not with_nodata:
        values = img_array.flatten()
        cval = np.delete(values, whr, None)

        return cval
    else:
        return np.delete(img_array, whr, None)
    

def ag_rst_to_refarray(rst: str, rshp: str | tuple | None = None, rmnd: bool = True) -> tuple[np.ndarray, object, tuple]:
    """
    Read a raster as the target array (Y) of a scikit-learn model.

    Parameters
    ----------
    rst : str
        Raster.
    rshp : str or tuple, optional
        ``'flatten'`` or a new shape.
    rmnd : bool, default True
        Remove NoData cells.

    Returns
    -------
    tuple
        (array, NoData value, original shape).
    """

    desc = arcpy.Describe(rst)

    # Get NoData value
    nd_val = desc.noDataValue

    # Get real data
    ynum = arcpy.RasterToNumPyArray(rst)

    _rshp = (-1, 1) if not rshp else ynum.shape[0] * ynum.shape[1] \
        if rshp == 'flatten' else rshp
    
    ynum = ynum.reshape(_rshp)

    # Remove NoData Values
    y = ynum[ynum != nd_val] if rmnd else ynum

    # Get Original raster Shape
    shp = (int(desc.height), int(desc.width))

    return y, nd_val, shp



def rst_to_lyr(r: str, lyrname: str | None = None) -> str:
    """
    Create a raster layer (``MakeRasterLayer``).

    Parameters
    ----------
    r : str
        Raster.
    lyrname : str, optional
        Layer name.

    Returns
    -------
    str
        Layer name.
    """

    from glass.pys.oss import fprop

    n = fprop(r, 'fn') if not lyrname or \
        type(lyrname) != str else lyrname
    
    lyr = arcpy.MakeRasterLayer_management(r, n, "", "", "1")
    
    return n

