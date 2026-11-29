"""
Read open GDAL raster datasets into NumPy arrays.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np
    from osgeo import gdal


import numpy as np

def imgsrc_to_num(img: gdal.Dataset, flatten: bool | None = None, with_nodata: bool = True) -> np.ndarray:
    """
    Read an open GDAL dataset into a NumPy array.

    Parameters
    ----------
    img : osgeo.gdal.Dataset
        Open raster.
    flatten : bool, optional
        If True, return a 1-D array.
    with_nodata : bool, default True
        If False, cells equal to the NoData value of band 1 are removed; the
        result is then always 1-D.

    Returns
    -------
    numpy.ndarray
        Raster values. Multi-band rasters give a ``(bands, rows, cols)`` array
        when not flattened.
    """

    if not flatten and with_nodata:
        return img.ReadAsArray()
    elif flatten and with_nodata:
        return img.ReadAsArray().flatten()
    elif flatten and not with_nodata:
        bnd = img.GetRasterBand(1)
        no_val = bnd.GetNoDataValue()
        values = img.ReadAsArray().flatten()

        return np.delete(values, np.where(values==no_val), None)
    else:
        bnd    = img.GetRasterBand(1)
        no_val = bnd.GetNoDataValue()
        values = img.ReadAsArray()

        return np.delete(values, np.where(values==no_val), None)

