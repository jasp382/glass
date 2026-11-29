"""
Write NumPy arrays to raster files.
"""

from __future__ import annotations

import numpy as np
from osgeo import gdal, gdal_array

from glass.prop.df import drv_name

"""
Array to Raster
"""

def obj_to_rst(inArray: np.ndarray, outRst: str, geotrans: tuple[float, ...], epsg: int,
               noData: int | float | None = None) -> str:
    """
    Write a 2-D array to a single-band raster file.

    The driver comes from the extension of ``outRst``; compression is applied
    when the driver supports it. The data type follows ``inArray.dtype``.

    Parameters
    ----------
    inArray : numpy.ndarray
        2-D array ``(rows, cols)``.
    outRst : str
        Output raster.
    geotrans : tuple of float
        GDAL geotransform ``(left, cell_x, 0, top, 0, cell_y)``.
    epsg : int
        EPSG code of the output.
    noData : int or float, optional
        NoData value (``0`` is accepted).

    Returns
    -------
    str
        ``outRst``.
    """

    from glass.prop.rst import compress_option
    from glass.prop.prj import epsg_to_wkt
    
    rows, cols = inArray.shape
    drv_n      = drv_name(outRst)
    driver     = gdal.GetDriverByName(drv_n)

    c_opt = compress_option(drv_n)
    if c_opt:
        out = driver.Create(
            outRst, cols, rows, 1,
            gdal_array.NumericTypeCodeToGDALTypeCode(inArray.dtype),
            options=[c_opt]
        )
    else:
        out = driver.Create(
            outRst, cols, rows, 1,
            gdal_array.NumericTypeCodeToGDALTypeCode(inArray.dtype)
        )
    
    out.SetGeoTransform(geotrans)

    outBand = out.GetRasterBand(1)
    
    if noData or noData==0:
        outBand.SetNoDataValue(noData)
        
    outBand.WriteArray(inArray)
    
    out.SetProjection(epsg_to_wkt(epsg))
    
    outBand.FlushCache()
    
    return outRst


def rst_from_origin(topleft: tuple[float, float], shape: tuple[int, int],
                    cellsize: tuple[float, float], rst: str, epsg: int) -> str:
    """
    Create a raster filled with ones from its origin, shape and cell size.

    Parameters
    ----------
    topleft : tuple of (float, float)
        Coordinates of the upper-left corner ``(left, top)``.
    shape : tuple of (int, int)
        ``(rows, cols)``.
    cellsize : tuple of (float, float)
        ``(cell_x, cell_y)``; ``cell_y`` is usually negative.
    rst : str
        Output raster.
    epsg : int
        EPSG code.

    Returns
    -------
    str
        ``rst``.
    """

    # GeoTransform Parameters
    left, top = topleft
    nrows, ncols = shape
    cellx, celly = cellsize

    res = np.ones((nrows, ncols))

    # Export
    gtrans = (left, cellx, 0, top, 0, celly)

    obj_to_rst(res, rst, gtrans, epsg)

    return rst

