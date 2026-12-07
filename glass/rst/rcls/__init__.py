"""
Reclassify Raster files
"""

from __future__ import annotations

import os
import numpy as np
from osgeo import gdal

from glass.prop.img import get_nd, rst_epsg
from glass.wt.rst   import obj_to_rst


def rcls_rst(inrst: str, rclsRules: dict | str, outrst: str, api: str = 'gdal', maintain_ext: bool = True) -> str:
    """
    Reclassify a raster (categorical values or intervals).

    Parameters
    ----------
    inrst : str
        Input raster.
    rclsRules : dict or str
        Rules: ``{old: new}`` or ``{(min, max): new}``; ``'*'`` sets the value
        of unmatched cells and ``'NoData'`` the value of NoData cells. GRASS
        also accepts a rules file.
    outrst : str
        Output raster (NoData 255 with ``gdal``).
    api : str, default 'gdal'
        ``'gdal'`` or ``'grass'``.
    maintain_ext : bool, default True
        Keep the full extent (False crops rows/columns with only NoData).

    Returns
    -------
    str
        ``outrst``.

    Raises
    ------
    ValueError
        If the input does not exist or ``api`` is unknown.
    """
    
    if api == 'gdal':
        from glass.rd.rsrc import imgsrc_to_num

        if not os.path.exists(inrst):
            raise ValueError(f'File {inrst} does not exist!')

        # Open Raster
        img = gdal.Open(inrst)

        epsg = rst_epsg(img)
    
        # Raster to Array
        rst_num = imgsrc_to_num(img)
    
        nodataVal = get_nd(img)
    
        rcls_num = np.full(rst_num.shape, 255, dtype=np.uint8)
    
        # Change values
        for k in rclsRules:
            if rclsRules[k] == 'NoData': continue
            
            if type(k) == str: continue
            
            elif type(k) == tuple:
                q = (rst_num > k[0]) & (rst_num <= k[1])
            
            else:
                q = rst_num == k
            
            np.place(rcls_num, q, rclsRules[k])
    
        if '*' in rclsRules and rclsRules['*'] != 'NoData':
            np.place(rcls_num, rcls_num == 255, rclsRules['*'])
    
        if 'NoData' in rclsRules and rclsRules['NoData'] != 'NoData':
            np.place(rcls_num, rst_num == nodataVal, rclsRules['NoData'])
        
        if not maintain_ext:
            from glass.rst.rshp import rshp_to_data

            left, cellx, z, top, c, celly = img.GetGeoTransform()

            clip_rcls, n_left, n_top = rshp_to_data(rcls_num, 255, left, cellx, top, celly)

            gt = (n_left, cellx, z, n_top, c, celly)
            return obj_to_rst(clip_rcls, outrst, gt, epsg, noData=255)
        else:
            return obj_to_rst(
                rcls_num, outrst, img.GetGeoTransform(),
                epsg, noData=255
            )
    
    elif api == "grass":
        from glass.pys.oss      import fprop
        from glass.pys.tm       import now_as_str
        from glass.wenv.grs     import grass_session
        from glass.rst.rcls.grs import rcls_rules

        ws, loc = os.path.dirname(outrst), f"loc_{now_as_str()}"

        gb = grass_session(ws, loc=loc, srs=inrst)

        from glass.it.rst import rst_to_grs, grs_to_rst
        from glass.rst.rcls.grs import grs_rcls

        rules = rcls_rules(rclsRules, os.path.join(ws, loc, 'rclsrules.txt'))

        grsrst = rst_to_grs(inrst)
        rclsrst = grs_rcls(grsrst, rules, fprop(outrst, 'fn'), as_cmd=True)

        grs_to_rst(rclsrst, outrst, as_cmd=True, dtype="Int32")
    
    else:
        raise ValueError(f"API {api} is not available")
    
    return outrst


def rcls_rasters(rules: list[dict]) -> None:
    """
    Reclassify several rasters with :func:`rcls_rst`.

    Parameters
    ----------
    rules : list of dict
        Items with ``'RASTER'``, ``'RULES'`` and ``'OUT'``.
    """

    for i in rules:
        rcls_rst(i["RASTER"], i["RULES"], i["OUT"], api="grass")


"""
Other tools
"""

def rstval_to_binrst(rst: str, outfld: str, fileformat: str | None = None,
                     api: str = 'numpy', chunksize: int = 2048,
                     unique_api: str = 'gdal', prefix: str | None = None,
                     max_values: int = 256) -> list[str]:
    """
    Write one binary raster per distinct value of a categorical raster
    (one-hot encoding, e.g. one layer per land-use class).

    Each output has 1 where the input has that value, 0 where it has another
    value and NoData (255) where the input is NoData. Useful to compute class
    proportions (e.g. with focal or zonal means) or as features for
    classification models.

    Parameters
    ----------
    rst : str
        Input raster with integer values (classes).
    outfld : str
        Output folder; files ``<prefix>_val<value><ext>``.
    fileformat : str, optional
        Output extension, default ``.tif``.
    api : str, default 'numpy'
        ``'numpy'``: reads the whole raster into memory (small/medium rasters).
        ``'grass'``: for big rasters - distinct values read in blocks and
        binary rasters made with GRASS GIS (``r.mapcalc``), without loading
        the raster into memory. A GRASS location is created in ``outfld``.
        ``'dask'``: for big rasters, without GRASS - the raster is opened as
        a dask array (rioxarray) and each binary raster is computed and
        written block by block (GeoTIFF only).
    chunksize : int, default 2048
        ``'grass'`` and ``'dask'``: block size (cells).
    unique_api : str, default 'gdal'
        ``'grass'`` only: how the distinct values are read in blocks,
        ``'gdal'`` or ``'dask'`` (see :func:`glass.prop.rst.rst_unique`).
    prefix : str, optional
        Prefix of the output names; input file name by default.
    max_values : int, default 256
        Maximum number of distinct values. Protects against continuous rasters
        (e.g. a DEM), which would produce one file per value.

    Returns
    -------
    list of str
        Output files, in the order of the values.

    Raises
    ------
    ValueError
        Unknown ``api``, non-integer values or more than ``max_values``
        distinct values.

    Examples
    --------
    >>> rstval_to_binrst('/data/cosc21.tif', '/data/cosc21_bin',
    ...                  api='grass', prefix='cosc21')
    ['/data/cosc21_bin/cosc21_val100.tif', ...]

    >>> rstval_to_binrst('/data/cosc21.tif', '/data/cosc21_bin',
    ...                  api='dask', chunksize=4096)
    """
    
    from glass.pys.oss import fprop
    from glass.prop.rst import rst_unique

    if api not in ('numpy', 'grass', 'dask'):
        raise ValueError("api must be 'numpy', 'grass' or 'dask'")

    ext = fileformat if fileformat else '.tif'
    ext = ext if ext.startswith('.') else f'.{ext}'
    fn  = prefix if prefix else fprop(rst, 'fn')
    ond = 255

    def _check(vals: list) -> list[int]:
        if len(vals) > max_values:
            raise ValueError((
                f"{rst} has {len(vals)} distinct values (max_values={max_values}); "
                "is it a categorical raster?"
            ))
        if any(float(v) != int(v) for v in vals):
            raise ValueError(f"{rst} has non-integer values")
        return [int(v) for v in vals]

    def _outs(vals: list[int]) -> list[str]:
        return [os.path.join(outfld, f'{fn}_val{v}{ext}') for v in vals]

    if api == 'numpy':
        rst_src = gdal.Open(rst, gdal.GA_ReadOnly)
        band    = rst_src.GetRasterBand(1)
        nd      = band.GetNoDataValue()
        rst_num = band.ReadAsArray()

        isnd = np.zeros(rst_num.shape, dtype=bool) if nd is None \
            else rst_num == nd
        if rst_num.dtype.kind == 'f':
            isnd |= np.isnan(rst_num)

        vals = _check(list(np.unique(rst_num[~isnd])))
        outs = _outs(vals)

        for v, out in zip(vals, outs):
            val_a = (rst_num == v).astype(np.uint8)
            val_a[isnd] = ond

            obj_to_rst(
                val_a, out, rst_src.GetGeoTransform(),
                rst_epsg(rst_src), noData=ond
            )
        
        rst_src = None
    
    elif api == 'dask':
        import threading
        import rioxarray

        if ext.lower() not in ('.tif', '.tiff'):
            raise ValueError("api='dask' only writes GeoTIFF files")

        arr = rioxarray.open_rasterio(
            rst, chunks={'x': chunksize, 'y': chunksize}, masked=True
        ).sel(band=1)

        vals = _check(rst_unique(rst, chunksize=chunksize, api='dask'))
        outs = _outs(vals)

        # masked=True: NoData is NaN
        valid = arr.notnull()
        lock  = threading.Lock()

        for v, out in zip(vals, outs):
            # 1 for the value, 0 for the others, 255 for NoData
            brst = (arr == v).astype('uint8').where(valid, ond).astype('uint8')
            brst.encoding = {}
            brst = brst.rio.write_nodata(ond)

            brst.rio.to_raster(
                out, tiled=True, compress='DEFLATE', lock=lock
            )
    
    else:
        from glass.pys.tm import now_as_str
        from glass.wenv.grs import grass_session

        # Distinct values, read in blocks
        vals = _check(rst_unique(rst, chunksize=chunksize, api=unique_api))
        outs = _outs(vals)

        # Location with the extent and resolution of the input
        grass_session(outfld, loc=f'loc_{now_as_str()}', srs=rst)

        from glass.it.rst import rst_to_grs, grs_to_rst
        from glass.rst.alg import grsrstcalc

        grst = rst_to_grs(rst, 'inrst', as_cmd=True)

        for v, out in zip(vals, outs):
            # NoData stays NoData; 1 for the value, 0 for the others
            brst = grsrstcalc(
                f'if({grst} == {v}, 1, 0)', f'bin_val{v}', ascmd=True
            )

            grs_to_rst(brst, out, as_cmd=True, dtype='Byte', nodata=ond)

    return outs
