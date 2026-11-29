"""
Read raster files into datasets, NumPy arrays or GeoDataFrames.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd
    import xarray as xr


import os
import numpy as np

from osgeo import gdal, gdal_array

import rioxarray as rio


def rst_to_dset(rsts: str | list[str], chunks: tuple[int, int] | None = None,
                api: str = 'rio') -> gdal.Dataset | xr.DataArray | list:
    """
    Open one or more raster files.

    Parameters
    ----------
    rsts : str or list of str
        Raster path(s).
    chunks : tuple of (int, int), optional
        With ``api='rio'``, Dask chunk size as ``(x, y)``.
    api : str, default 'rio'
        ``'rio'`` opens with ``rioxarray`` (masked, single band squeezed);
        ``'gdal'`` opens with ``gdal.Open``.

    Returns
    -------
    osgeo.gdal.Dataset, xarray.DataArray or list
        One dataset, or a list if several rasters were given.

    Raises
    ------
    ValueError
        If ``api`` is not ``'rio'`` or ``'gdal'``.
    """

    from glass.pys import obj_to_lst

    rsts = obj_to_lst(rsts)

    if api == 'gdal':
        ds = [gdal.Open(r) for r in rsts]
    
    elif api == 'rio':
        if chunks:
            cx, cy = chunks 
            ck = {'x': cx, 'y': cy}
        
        else:
            ck = None
        
        ds = [rio.open_rasterio(
            r, chunks=ck, masked=True
        ).squeeze() for r in rsts]
    
    else:
        raise ValueError(f'{api} API is not available')
    
    return ds if len(rsts) > 1 else ds[0]


def rst_to_array(r: str, flatten: bool = False, with_nodata: bool = True) -> np.ndarray:
    """
    Read a raster file into a NumPy array.

    Parameters
    ----------
    r : str
        Raster path.
    flatten : bool, default False
        If True, return a 1-D array.
    with_nodata : bool, default True
        If False, NoData cells are removed (the result is then 1-D).

    Returns
    -------
    numpy.ndarray
        Raster values.

    See Also
    --------
    glass.rd.rsrc.imgsrc_to_num : Same for an open GDAL dataset.
    """

    from glass.rd.rsrc import imgsrc_to_num
    
    img = gdal.Open(r)

    return imgsrc_to_num(img, flatten=flatten, with_nodata=with_nodata)


def rst_to_geodf(in_rst: str) -> gpd.GeoDataFrame:
    """
    Convert a single-band raster into a point GeoDataFrame (one point per cell).

    NoData cells are skipped. Points are placed at cell centres.

    Parameters
    ----------
    in_rst : str
        Raster path.

    Returns
    -------
    geopandas.GeoDataFrame
        Points with a ``Value`` column and the raster SRS.
    """

    import pandas       as pd
    from glass.dtt.pd.dagg import dfcolstorows
    from glass.it.pd       import pnt_dfwxy_to_geodf
    from glass.prop.prj    import rst_epsg
        
    src = gdal.Open(in_rst)
    num = src.ReadAsArray()
    ndval = src.GetRasterBand(1).GetNoDataValue()

    left, cellx, z, top, c, celly = src.GetGeoTransform()

    numdf = pd.DataFrame(num)
    numdf['idx'] = numdf.index

    res = dfcolstorows(numdf, 'col', 'val', colFid='idx')

    res = res[res.val != ndval]

    res['x'] = (left + (cellx / 2)) + (cellx * res.col)
    res['y'] = (top + (celly / 2)) + (celly * res.idx)

    res.drop(['col', 'idx'], axis=1, inplace=True)
    res.rename(columns={'val' : 'Value'}, inplace=True)

    geodf = pnt_dfwxy_to_geodf(res, 'x', 'y', rst_epsg(in_rst))

    return geodf


def array_to_geodf(np_arr: np.ndarray, geo_params: tuple[float, ...], epsg: int,
                   ndval: int | float) -> gpd.GeoDataFrame:
    """
    Convert a 2-D array into a point GeoDataFrame (one point per cell).

    Parameters
    ----------
    np_arr : numpy.ndarray
        2-D array of values.
    geo_params : tuple of float
        GDAL geotransform ``(left, cell_x, 0, top, 0, cell_y)``.
    epsg : int
        EPSG code of the output.
    ndval : int or float
        NoData value; these cells are skipped.

    Returns
    -------
    geopandas.GeoDataFrame
        Points at cell centres with a ``Value`` column.
    """

    import pandas as pd
    from glass.dtt.pd.dagg import dfcolstorows
    from glass.it.pd   import pnt_dfwxy_to_geodf

    left, cellx, z, top, c, celly = geo_params

    numdf = pd.DataFrame(np_arr)
    numdf['idx'] = numdf.index

    res = dfcolstorows(numdf, 'col', 'val', colFid='idx')

    res = res[res.val != ndval]

    res['x'] = (left + (cellx / 2)) + (cellx * res.col)
    res['y'] = (top + (celly / 2)) + (celly * res.idx)

    res.drop(['col', 'idx'], axis=1, inplace=True)
    res.rename(columns={'val' : 'Value'}, inplace=True)

    geodf = pnt_dfwxy_to_geodf(res, 'x', 'y', epsg)

    return geodf


def rst_to_refarray(r: str, rshp: str | tuple[int, ...] | None = None,
                    rmnd: bool = True) -> tuple[np.ndarray, int | float | None, tuple[int, int]]:
    """
    Read a reference raster as the target array (``y``) of a scikit-learn model.

    Parameters
    ----------
    r : str
        Raster path (band 1 is read).
    rshp : str or tuple of int, optional
        Shape of the output: ``(-1, 1)`` by default, ``'flatten'`` for 1-D, or
        any shape accepted by ``numpy.reshape``.
    rmnd : bool, default True
        If True, NoData cells are removed (the result is then 1-D).

    Returns
    -------
    y : numpy.ndarray
        Raster values.
    nodata : int, float or None
        NoData value of band 1.
    shape : tuple of (int, int)
        Original raster shape ``(rows, cols)``.
    """

    ysrc = gdal.Open(r, gdal.GA_ReadOnly)

    # Get NoData value
    nd_val = ysrc.GetRasterBand(1).GetNoDataValue()

    # Get real data
    ynum = ysrc.GetRasterBand(1).ReadAsArray()

    _rshp = (-1, 1) if not rshp else ynum.shape[0] * ynum.shape[1] \
        if rshp == 'flatten' else rshp
    
    ynum = ynum.reshape(_rshp)

    # Remove NoData Values
    y = ynum[ynum != nd_val] if rmnd else ynum

    # Get Shape
    shp = (ysrc.RasterYSize, ysrc.RasterXSize)

    return y, nd_val, shp


def rsts_to_featarray(imgvar: str | list[str]) -> tuple[np.ndarray, np.ndarray]:
    """
    Read rasters as the feature array (``X``) of a scikit-learn model.

    Every band of every raster is a feature. All rasters must have the same
    number of rows and columns.

    Parameters
    ----------
    imgvar : str or list of str
        Raster path(s).

    Returns
    -------
    X : numpy.ndarray
        ``float32`` array of shape ``(rows, cols, n_features)``.
    X_flat : numpy.ndarray
        Same values reshaped to ``(rows * cols, n_features)``.

    Raises
    ------
    ValueError
        If a single path does not exist or the rasters have different shapes.
    """

    if type(imgvar) == str and os.path.isfile(imgvar):
        imgvar = [imgvar]
    
    elif type(imgvar) == str and not os.path.isfile(imgvar):
        raise ValueError('imgvar is not valid; it is a string but not an existing file')
    
    # Open feature images
    img_var = [gdal.Open(i, gdal.GA_ReadOnly) for i in imgvar]

    # Get band number of each raster
    img_bnd = [i.RasterCount for i in img_var]

    # Check images shape
    ref_shp = (img_var[0].RasterYSize, img_var[0].RasterXSize)
    if len(img_var) > 1:
        for r in range(1, len(img_var)):
            rst_shp = (img_var[r].RasterYSize, img_var[r].RasterXSize)

            if ref_shp != rst_shp:
                raise ValueError(
                    'There are at least two raster files with different shape'
                )
    
    # Get features number
    nvar = sum(img_bnd)

    # Convert feature images to array
    X = np.zeros(
        (ref_shp[0], ref_shp[1], nvar),
        np.float32
    )

    f = 0
    for r in range(len(img_var)):
        for b in range(img_bnd[r]):
            X[:, :, f] = img_var[r].GetRasterBand(b + 1).ReadAsArray()

            f += 1
    
    # Reshape
    nshp = (X.shape[0] * X.shape[1], X.shape[2])
    n_x = X[:, :, :nvar].reshape(nshp)

    return X, n_x

