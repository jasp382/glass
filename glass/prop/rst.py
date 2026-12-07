"""
Raster file properties: data type, extent, cell size, shape, NoData,
values, statistics, snapping and GRASS ``r.report`` reports.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np
    import pandas as pd


import os
from osgeo import gdal, gdal_array

from glass.pys.char import random_str
from glass.pys.oss  import del_file
from glass.rd       import tbl_to_obj
from glass.pd.cols  import splitcol_to_newcols


def compress_option(drv: str) -> str | None:
    """
    Return the GDAL creation option used to compress rasters of a driver.

    Parameters
    ----------
    drv : str
        GDAL driver name.

    Returns
    -------
    str or None
        ``'COMPRESS=LZW'`` for ``'GTiff'``, None for other drivers.
    """

    if drv == 'GTiff':
        return 'COMPRESS=LZW'
    else:
        return None


def rst_dtype(rst: str) -> type:
    """
    Return the NumPy data type of band 1 of a raster.

    Parameters
    ----------
    rst : str
        Raster file.

    Returns
    -------
    type
        NumPy type (e.g. ``numpy.uint8``, ``numpy.float32``).
    """

    img = gdal.Open(rst, gdal.GA_ReadOnly)

    bnd = img.GetRasterBand(1).DataType

    return gdal_array.GDALTypeCodeToNumericTypeCode(bnd)


def rst_geoprop(rst: str) -> tuple[float, float, float, float]:
    """
    Return the origin and cell size of a raster file.

    Parameters
    ----------
    rst : str
        Raster file.

    Returns
    -------
    tuple of float
        ``(left, cell_x, top, cell_y)``.
    """

    from glass.prop.img import img_geoprop

    img = gdal.Open(rst)

    return img_geoprop(img)


def rst_fullprop(rst: str) -> tuple[tuple[float, float, float, float],
                                 tuple[float, float], tuple[int, int]]:
    """
    Return the extent, cell size and shape of a raster file.

    Parameters
    ----------
    rst : str
        Raster file.

    Returns
    -------
    extent : tuple of float
        ``(left, right, bottom, top)``.
    cellsize : tuple of float
        ``(cell_x, cell_y)``.
    shape : tuple of int
        ``(rows, cols)``.
    """

    img = gdal.Open(rst)

    lnhs = int(img.RasterYSize)
    cols = int(img.RasterXSize)

    left, cellx, z, top, c, celly = img.GetGeoTransform()

    right  = left + (cols * cellx)
    bottom = top  - (lnhs * abs(celly))

    extent   = (left, right, bottom, top)
    cellsize = (cellx, celly)
    shape    = (lnhs, cols)

    return extent, cellsize, shape


def rst_ext(rst: str) -> list[float]:
    """
    Return the extent of a raster file.

    Parameters
    ----------
    rst : str
        Raster file.

    Returns
    -------
    list of float
        ``[left, right, bottom, top]``.
    """
        
    img = gdal.Open(rst)
        
    lnhs = int(img.RasterYSize)
    cols = int(img.RasterXSize)
        
    left, cellx, z, top, c, celly = img.GetGeoTransform()
        
    right  = left + (cols * cellx)
    bottom = top  - (lnhs * abs(celly))
        
    extent = [left, right, bottom, top]
    
    return extent


def rst_shape(rst: str | list[str]) -> list[int] | dict[str, list[int]]:
    """
    Return the number of rows and columns of one or more rasters.

    The rasters are read into memory.

    Parameters
    ----------
    rst : str or list of str
        Raster file(s).

    Returns
    -------
    list of int or dict
        ``[rows, cols]`` for one raster; ``{path: [rows, cols]}`` for several.
    """
    
    from glass.pys    import obj_to_lst
    from glass.rd.rst import rst_to_array
    
    rst    = obj_to_lst(rst)
    shapes = {}
        
    for r in rst:
        array     = rst_to_array(r)
        lnh, cols = array.shape
            
        shapes[r] = [lnh, cols]
            
        del array
    
    return shapes if len(rst) > 1 else shapes[rst[0]]


def get_cellsize(rst: str) -> list[float]:
    """
    Return the cell size of a raster file.

    Parameters
    ----------
    rst : str
        Raster file.

    Returns
    -------
    list of float
        ``[cell_x, cell_y]``; ``cell_y`` is usually negative.
    """

    img = gdal.Open(rst)

    left, cellx, z, top, c, celly = img.GetGeoTransform()

    return [cellx, celly]


def rst_cellsize(rst: str | list[str], xy: bool = False, bnd: int | None = None,
                 gisApi: str = 'gdal') -> float | tuple[float, float] | dict:
    """
    Return the cell size of one or more rasters.

    Parameters
    ----------
    rst : str or list of str
        Raster file, folder with rasters (``'gdal'`` only), list of rasters
        (``'gdal'`` only) or a GRASS raster name (``'pygrass'``).
    xy : bool, default False
        If True, return ``(cell_x, cell_y)`` instead of ``cell_x`` only.
    bnd : int, optional
        Not used.
    gisApi : str, default 'gdal'
        ``'gdal'``, ``'qgis'`` or ``'pygrass'`` (returns the N-S resolution).

    Returns
    -------
    float, tuple or dict
        Cell size of one raster, or ``{path: cell_size}`` for several
        (``'gdal'``).

    Raises
    ------
    ValueError
        If ``rst`` is not a valid path/list or ``gisApi`` is not supported.
    """
    
    import os
    
    if gisApi == 'gdal':
        from glass.prop.img import get_cell_size

        if type(rst) != list:
            if os.path.exists(rst) and os.path.isdir(rst):
                from glass.pys.oss import lst_ff
                from glass.prop.df import raster_formats

                rsts = lst_ff(rst, file_format=raster_formats())
            
            elif os.path.exists(rst) and os.path.isfile(rst):
                rsts = [rst]
            else:
                raise ValueError((
                    'Invalid object rst. Please insert a path to a raster, '
                    'a path to a directory with rasters or a list with '
                    'rasters path.'
                ))
        
        else:
            rsts = rst
        
        cs = {}
        for r in rsts:
            imgsrc = gdal.Open(r)

            cs[r] = get_cell_size(
                imgsrc) if xy else get_cell_size(imgsrc)[0]
        
        return cs[rsts[0]] if len(rsts) == 1 else cs
    
    elif gisApi == 'qgis':
        from qgis.core import QgsRasterLayer
        
        rasterLyr = QgsRasterLayer(rst, "lyr")
        x = rasterLyr.rasterUnitsPerPixelX()
        
        if xy:
            y = rasterLyr.rasterUnitsPerPixelY()
            
            return x, y
        else:
            return x
    
    elif gisApi == 'pygrass':
        import grass.script as grass
        
        dic = grass.raster.raster_info(rst)
        
        return dic['nsres']
    
    else:
        raise ValueError('The api {} is not available'.format(gisApi))


def get_cell_coord(line: int, column: int, xmin: float, ymax: float,
                   cellwidth: float, cellheight: float) -> tuple[float, float]:
    """
    Return the coordinates of the centre of a cell given its row and column.

    Parameters
    ----------
    line : int
        Row index (0 at the top).
    column : int
        Column index (0 at the left).
    xmin : float
        Left coordinate of the raster.
    ymax : float
        Top coordinate of the raster.
    cellwidth : float
        Cell width (positive).
    cellheight : float
        Cell height (positive).

    Returns
    -------
    tuple of (float, float)
        ``(x, y)`` of the cell centre.
    """
    
    x = xmin + (column * cellwidth) + (cellwidth / 2)
    
    y = ymax - ( line * cellheight) - (cellheight / 2)
    
    return x, y


def get_cell_idx(array: np.ndarray, x: float, y: float, xmin: float, ymax: float,
                 cell_width: float, cell_height: float) -> tuple[int, int]:
    """
    Return the row and column of the cell containing a point.

    Parameters
    ----------
    array : numpy.ndarray
        Raster array (not used; kept for compatibility).
    x, y : float
        Point coordinates.
    xmin : float
        Left coordinate of the raster.
    ymax : float
        Top coordinate of the raster.
    cell_width : float
        Cell width (positive).
    cell_height : float
        Cell height (positive).

    Returns
    -------
    tuple of (int, int)
        ``(row, col)``.
    """

    colIdx = int((x - xmin) / cell_width)
    rowIdx = int((ymax -y) / cell_height)

    return rowIdx, colIdx


def count_cells(raster: str, countNodata: bool | None = None) -> int:
    """
    Count the cells of a raster.

    Parameters
    ----------
    raster : str
        Raster file.
    countNodata : bool, optional
        If True, count all cells; otherwise count only valid cells (using the
        mask band of band 1, read block by block).

    Returns
    -------
    int
        Number of cells.
    """
    
    from glass.rd.rst  import rst_to_array
    from glass.pys.num import count_where

    src = gdal.Open(raster)
    
    #a = rst_to_array(raster)
    
    lnh, col = int(src.RasterYSize), int(src.RasterXSize)
    nrcell   = lnh * col
    
    if countNodata:
        return nrcell
    
    else:
        band = src.GetRasterBand(1)

        mask_band = band.GetMaskBand()

        ndcount = 0

        block_x, block_y = mask_band.GetBlockSize()

        for y in range(0, lnh, block_y):
            rows = min(block_y, lnh - y)
            for x in range(0, col, block_x):
                cols = min(block_x, col - x)

                data = mask_band.ReadRaster(
                    x, y, cols, rows,
                    buf_xsize=cols, buf_ysize=rows,
                    buf_type=gdal.GDT_Byte
                )

                ndcount += data.count(b'\x00')

        return nrcell - ndcount


def get_nodata(r: str) -> int | float | None:
    """
    Return the NoData value of band 1 of a raster file.

    Parameters
    ----------
    r : str
        Raster file.

    Returns
    -------
    int, float or None
        NoData value, or None if not set.
    """
    
    gisApi = 'gdal'
    
    if gisApi == 'gdal':
        from glass.prop.img import get_nd
        
        img = gdal.Open(r)
        
        ndVal = get_nd(img)
    
    else:
        raise ValueError(f'The api {gisApi} is not available')
    
    return ndVal


def rst_unique(rst: str, chunksize: int | None = None, api: str = 'gdal') -> list:
    """
    List the distinct values of a raster (NoData excluded).

    Parameters
    ----------
    rst : str
        Raster file.
    chunksize : int, optional
        Read the raster in blocks of ``chunksize`` x ``chunksize`` cells, so
        that big rasters do not have to fit in memory. By default the whole
        raster is read at once (``'gdal'`` only).
    api : str, default 'gdal'
        ``'gdal'``: blocks read one after the other with GDAL.
        ``'dask'``: raster opened with rioxarray as a dask array
        (``chunksize`` defaults to 2048); blocks can be processed in
        parallel.

    Returns
    -------
    list
        Sorted distinct values.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """
    
    import numpy

    if api not in ('gdal', 'dask'):
        raise ValueError("api must be 'gdal' or 'dask'")

    if api == 'dask':
        import dask.array as da
        import rioxarray

        cs  = chunksize if chunksize else 2048
        arr = rioxarray.open_rasterio(
            rst, chunks={'x': cs, 'y': cs}, masked=True
        ).sel(band=1)

        # masked=True: NoData becomes NaN
        v = da.unique(arr.data).compute()
        v = v[~numpy.isnan(v)]

        return list(numpy.sort(v))
    
    if not chunksize:
        from glass.rd.rst import rst_to_array

        v = numpy.unique(rst_to_array(rst, flatten=True, with_nodata=False))
    
        return list(v)
    
    src  = gdal.Open(rst, gdal.GA_ReadOnly)
    band = src.GetRasterBand(1)
    nd   = band.GetNoDataValue()

    vals = None
    for yoff in range(0, src.RasterYSize, chunksize):
        rows = min(chunksize, src.RasterYSize - yoff)

        for xoff in range(0, src.RasterXSize, chunksize):
            cols = min(chunksize, src.RasterXSize - xoff)

            a = band.ReadAsArray(xoff, yoff, cols, rows)

            if nd is not None:
                a = a[a != nd]
            if a.dtype.kind == 'f':
                a = a[~numpy.isnan(a)]

            u = numpy.unique(a)
            vals = u if vals is None else numpy.union1d(vals, u)
    
    src = None

    return [] if vals is None else list(vals)

"""
Raster Statistics
"""

def rst_stats(rst: str, bnd: int | None = None) -> dict[str, float]:
    """
    Return basic statistics of a raster band (computed exactly by GDAL).

    Parameters
    ----------
    rst : str
        Raster file.
    bnd : int, optional
        Band number; band 1 if omitted.

    Returns
    -------
    dict of {str: float}
        Keys ``'MIN'``, ``'MAX'``, ``'MEAN'``, ``'STDEV'``.
    """
        
    r = gdal.Open(rst)
        
    bnd = r.GetRasterBand(1 if not bnd else bnd)
    stats = bnd.GetStatistics(True, True)
        
    dicStats = {
        'MIN' : stats[0], 'MAX' : stats[1], 'MEAN' : stats[2],
        "STDEV" : stats[3]
    }
    
    return dicStats


def frequencies(r: str | gdal.Dataset | np.ndarray, excludeNoData: bool = True) -> dict:
    """
    Return the number of cells of each value of an integer raster.

    Parameters
    ----------
    r : str, osgeo.gdal.Dataset or numpy.ndarray
        Raster file, open dataset or 2-D array of non-negative integers.
    excludeNoData : bool, default True
        If True, omit the NoData value (only for files and datasets).

    Returns
    -------
    dict
        ``{value: n_cells}``.
    """
    
    import numpy as np
    from glass.prop.img import get_nd
    
    if type(r).__name__ == 'str':
        img = gdal.Open(r)
        arr = img.ReadAsArray()
    elif type(r).__name__ == 'Dataset':
        img = r
        arr = img.ReadAsArray()
    else:
        img = None
        arr = r
    
    unique = list(np.unique(arr))
    
    one_arr = arr.reshape(arr.shape[0] * arr.shape[1])
    
    freq    = np.bincount(one_arr)
    freq    = freq[freq != 0]
    
    if excludeNoData:
        if type(r).__name__ == 'str' or type(r).__name__ == 'Dataset':
            ndval = get_nd(img)
            return {
                unique[i] : freq[i] for i in range(len(unique)) \
                    if unique[i] != ndval
            }
        
        else:
            return {unique[i] : freq[i] for i in range(len(unique))}
    else:
        return {unique[i] : freq[i] for i in range(len(unique))}


def get_percentage_value(rst: str, value: int | float, includeNodata: bool | None = None) -> float:
    """
    Return the percentage of cells of a raster with a given value.

    Parameters
    ----------
    rst : str
        Raster file.
    value : int or float
        Value to count.
    includeNodata : bool, optional
        If True, NoData cells count in the total.

    Returns
    -------
    float
        Percentage (0-100).
    """
    
    from glass.pys.num  import count_where
    from glass.rd.rst   import rst_to_array
    from glass.prop.rst import get_nodata
    
    array = rst_to_array(rst)
    
    lnh, col = array.shape
    nrcell = lnh * col
    
    if not includeNodata:
        nd = get_nodata(rst)
        
        nd_cells = count_where(array, array == nd)
        
        nrcell = nrcell - nd_cells
    
    valCount = count_where(array, array == value)
    
    perc = (valCount / float(nrcell)) * 100
    
    return perc


def percentage_nodata(rst: str) -> float:
    """
    Return the percentage of NoData cells of a raster.

    Parameters
    ----------
    rst : str
        Raster file.

    Returns
    -------
    float
        Percentage (0-100).
    """
    
    from glass.pys.num  import count_where
    from glass.rd.rst   import rst_to_array
    from glass.prop.rst import get_nodata
    
    array = rst_to_array(rst)
    
    lnh, col = array.shape
    nrcell = lnh * col
    
    nd = get_nodata(rst)
    nd_cells = count_where(array, array == nd)
    
    perc = (nd_cells / float(nrcell)) * 100
    
    return perc


"""
Snap Raster 
"""

def adjust_ext_to_snap(outExt: str, snapRst: str) -> tuple[float, float, int, int, float]:
    """
    Compute the origin and shape of a raster covering a given extent and
    aligned with the cells of another raster.

    Parameters
    ----------
    outExt : str
        Raster or vector file with the desired extent.
    snapRst : str
        Raster whose cell grid (origin and cell size) must be matched.

    Returns
    -------
    tuple
        ``(left, top, n_rows, n_cols, cell_size)`` of the output raster.

    Raises
    ------
    ValueError
        If the inputs are not raster/vector files or the extents do not
        overlap.
    """
    
    from glass.prop.df  import is_shp, is_rst
    from glass.prop.rst import rst_ext
    from glass.gp.gobj     import new_pnt, create_polygon
    
    # Check if outExt is a raster or not
    isRst = is_rst(outExt)
    
    if isRst:
        shpAExt = rst_ext(outExt)
    
    else:
        isShp = is_shp(outExt)
        
        if isShp:
            from glass.prop.shp import get_ext
            
            shpAExt = get_ext(outExt)
        
        else:
            raise ValueError((
                "outExt value should be a path to a SHP or to a Raster file"
            ))
    
    # Check if snapRst is a raster
    isRst = is_rst(snapRst)
    
    if not isRst:
        raise ValueError((
            "snapRst should be a path to a raster file"
        ))
    
    # Get snapRst Extent
    snapRstExt = rst_ext(snapRst)
    
    # Get cellsize
    csize = get_cellsize(snapRst)
    
    # Find extent point of outExt inside the two extents
    # This will be used as pseudo origin
    
    snapRstPnt = [
        new_pnt(snapRstExt[0], snapRstExt[3]),
        new_pnt(snapRstExt[1], snapRstExt[3]),
        new_pnt(snapRstExt[1], snapRstExt[2]),
        new_pnt(snapRstExt[0], snapRstExt[2]),
        new_pnt(snapRstExt[0], snapRstExt[3]),
    ]
    
    poly_snap_rst = create_polygon(snapRstPnt)
    
    outExtPnt = {
        'top_left'     : new_pnt(shpAExt[0], shpAExt[3]),
        'top_right'    : new_pnt(shpAExt[1], shpAExt[3]),
        'bottom_right' : new_pnt(shpAExt[1], shpAExt[2]),
        'bottom_left'  : new_pnt(shpAExt[0], shpAExt[2])
    }
    
    out_rst_pseudo = {}
    for pnt in outExtPnt:
        out_rst_pseudo[pnt] = outExtPnt[pnt].Intersects(poly_snap_rst)
    
    pseudoOrigin = outExtPnt['top_left'] if out_rst_pseudo['top_left'] else \
        outExtPnt['bottom_left'] if out_rst_pseudo['bottom_left'] else \
        outExtPnt['top_right'] if out_rst_pseudo['top_right'] else \
        outExtPnt['bottom_right'] if out_rst_pseudo['bottom_right'] else None
        
    if not pseudoOrigin:
        raise ValueError((
            'Extents doesn\'t have overlapping areas'
        ))
    
    pseudoOriginName = 'top_left' if out_rst_pseudo['top_left'] else \
        'bottom_left' if out_rst_pseudo['bottom_left'] else \
        'top_right' if out_rst_pseudo['top_right'] else \
        'bottom_right' if out_rst_pseudo['bottom_right'] else None
    
    # Get out Raster Shape
    n_col = int((shpAExt[1] - shpAExt[0]) / csize)
    n_row = int((shpAExt[3] - shpAExt[2]) / csize)
    
    # Get Output Raster real origin/top left
    yName, xName = pseudoOriginName.split('_')
    
    if xName == 'left':
        # Obtain left of output Raster
        left_out_rst = snapRstExt[0] + (
            csize * int((shpAExt[0] - snapRstExt[0]) / csize))
    
    else:
        # obtain right of output Raster
        right_out_rst = snapRstExt[1] - (
            csize * int((snapRstExt[1] - shpAExt[1]) / csize))
        
        # Use right to obtain left coordinate
        left_out_rst = right_out_rst - (n_col * csize)
    
    if yName == 'top':
        # Obtain top of output Raster
        top_out_rst = snapRstExt[3] - (
            csize * int((snapRstExt[3] - shpAExt[3]) / csize))
        
    else:
        # obtain bottom of output raster
        bot_out_rst = snapRstExt[2] + (
            csize * int((shpAExt[2] - snapRstExt[2]) / csize))
        
        # use bottom to find the top of the output raster
        top_out_rst = bot_out_rst + (n_row * csize)
        
    return left_out_rst, top_out_rst, n_row, n_col, csize


"""
Get Raster properties by using GRASS GIS tools
"""

def raster_report(rst: str, rel: str, _units: str | list[str] | None = None,
                  ascmd: bool | None = None) -> str:
    """
    Write a GRASS GIS ``r.report`` of a raster to a text file.

    Must run inside a GRASS session.

    Parameters
    ----------
    rst : str
        GRASS raster name.
    rel : str
        Output text file.
    _units : str or list of str, optional
        Report units: ``'mi'`` (square miles), ``'me'`` (square metres),
        ``'k'`` (square km), ``'a'`` (acres), ``'h'`` (hectares), ``'c'``
        (cells), ``'p'`` (percent cover).
    ascmd : bool, optional
        If True, run ``r.report`` as a shell command instead of through
        ``pygrass``.

    Returns
    -------
    str
        ``rel``.
    """
    
    if not ascmd:
        from grass.pygrass.modules import Module
    
        report = Module(
            "r.report", map=rst, flags="h", output=rel,
            units=_units, run_=False, quiet=True
        )
    
        report()
    
    else:
        from glass.pys import obj_to_lst, execmd

        units = f" units={','.join(obj_to_lst(_units))}" if _units else ""
        
        rcmd = execmd((
            f"r.report map={rst} output={rel}"
            f"{units} -h"
        ))
    
    return rel


def san_report_combine(rst: str, UNITS: str | list[str] | None = None) -> pd.DataFrame:
    """
    Run ``r.report`` on the output of ``r.cross``/combine and parse it.

    Parameters
    ----------
    rst : str
        GRASS raster produced by combining two rasters.
    UNITS : str or list of str, optional
        Units passed to :func:`raster_report`.

    Returns
    -------
    pandas.DataFrame
        Columns ``new_value``, ``first_raster_val``, ``second_raster_val``,
        ``n_cells``.
    """

    report = raster_report(rst, os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        f"{random_str(6)}.txt"
    ), _units=UNITS)
    
    repdata = tbl_to_obj(report, _delimiter="z")
    
    repdata.rename(columns={repdata.columns.values[0] : 'data'}, inplace=True)
    repdata.drop([
        0, 1, 2, 3, repdata.shape[0]-1, repdata.shape[0]-2,
        repdata.shape[0]-3, repdata.shape[0]-4
    ], axis=0, inplace=True)
    
    repdata["data"] = repdata.data.str.replace(
        ' ', '').str.replace('.', '').str.replace(
            'category', '').str.replace(
                "Category", '').str.replace(';', '|')
    
    repdata["data"] = repdata.data.str[1:-1]
    
    repdata = splitcol_to_newcols(repdata, "data", "|", {
        0 : "new_value", 1 : "first_raster_val",
        2 : "second_raster_val", 3 : "n_cells"
    })

    del_file(report)
    
    return repdata

