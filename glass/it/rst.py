"""
Convert raster data between formats (GDAL, GeoPackage, GRASS GIS, SAGA,
netCDF) and split rasters into bands or tiles.
"""

from __future__ import annotations

import os
import numpy as np
from osgeo import gdal

from glass.wt.rst   import obj_to_rst
from glass.prop.img import rst_epsg
from glass.pys     import execmd
from glass.prop.df import drv_name



"""
Conversion between formats
"""

def rst_to_rst(inRst: str, outRst: str) -> str:
    """
    Convert a raster to another format with ``gdal_translate``.

    Parameters
    ----------
    inRst : str
        Input raster (any GDAL dataset name, e.g. ``NETCDF:"f.nc":var``).
    outRst : str
        Output raster; the driver comes from the extension.

    Returns
    -------
    str
        ``outRst``.
    """
    
    outDrv = drv_name(outRst)
    cmd = f'gdal_translate -of {outDrv} {inRst} {outRst}'
    
    cmdout = execmd(cmd)
    
    return outRst


def rsts_to_gpkg(in_rsts: str | list[str], gpkg: str, rst_ff: str = '.tif',
                 basename: str | None = None) -> str:
    """
    Store several rasters as tables of one GeoPackage.

    ``float64`` rasters are written as ``Float32``.

    Parameters
    ----------
    in_rsts : str or list of str
        Raster file, list of files or folder.
    gpkg : str
        Output GeoPackage; rasters are appended if it exists.
    rst_ff : str, default '.tif'
        Extension of the rasters to read when ``in_rsts`` is a folder.
    basename : str, optional
        Table name prefix: tables are named ``<basename>_<last part of the file
        name after '_'>``. File names are used otherwise.

    Returns
    -------
    str
        ``gpkg``.
    """

    from glass.pys.oss  import fprop
    from glass.prop.rst import rst_dtype

    if type(in_rsts) == list:
        rsts = in_rsts
    
    elif os.path.isdir(in_rsts):
        from glass.pys.oss import lst_ff

        rsts = lst_ff(in_rsts, file_format='.tif' if not rst_ff else rst_ff)
    
    else:
        rsts = [in_rsts]

    for r in range(len(rsts)):
        rst_type = rst_dtype(rsts[r])
        ot = ' -ot Float32' if rst_type == np.float64 else ''

        tname = fprop(rsts[r], 'fn') if not basename else \
            f"{basename}_{fprop(rsts[r], 'fn').split('_')[-1]}"
        
        if not r and not os.path.exists(gpkg):
            cmd = (
                f"gdal_translate -of GPKG {rsts[r]} {gpkg} "
                f"-CO RASTER_TABLE={tname}{ot}"
            )
            
        else:
            cmd = (
                f"gdal_translate -of GPKG {rsts[r]} {gpkg} "
                "-co APPEND_SUBDATASET=YES -CO "
                f"RASTER_TABLE={tname}{ot}"
            )
        
        rcmd = execmd(cmd)

    return gpkg


def gpkgrst_to_rst(gpkg: str, tbl: str, outrst: str) -> str:
    """
    Export band 1 of a GeoPackage raster table to a raster file.

    Parameters
    ----------
    gpkg : str
        GeoPackage.
    tbl : str
        Raster table.
    outrst : str
        Output raster; the driver comes from the extension.

    Returns
    -------
    str
        ``outrst``.
    """

    from glass.pys     import execmd
    from glass.prop.df import drv_name

    rcmd = execmd((
        f"gdal_translate -of {drv_name(outrst)} {gpkg} "
        f"{outrst} -b 1 -oo TABLE={tbl}"
    ))

    return outrst


def rst_to_grs(rst: str, grst: str | None = None, lmtExt: bool | None = None,
               as_cmd: bool | None = None) -> str:
    """
    Import a raster into the current GRASS GIS mapset (``r.in.gdal -o``).

    Parameters
    ----------
    rst : str
        Raster file.
    grst : str, optional
        Name of the GRASS raster; lower-case file name if omitted.
    lmtExt : bool, optional
        If True, limit the import to the current region (``-r``).
    as_cmd : bool, optional
        If True, run as a shell command instead of through ``pygrass``.

    Returns
    -------
    str
        Name of the GRASS raster.
    """

    from glass.pys.oss import fprop

    grst = fprop(rst, 'fn', forceLower=True) if not grst else grst
    
    if not as_cmd:
        from grass.pygrass.modules import Module
        
        __flag = 'o' if not lmtExt else 'or'
        
        m = Module(
            "r.in.gdal", input=rst, output=grst, flags=__flag,
            overwrite=True, run_=False, quiet=True,
        )
        
        m()
    
    else:
        from glass.pys import execmd
        
        rcmd = execmd((
            f"r.in.gdal input={rst} output={grst} -o"
            f"{'' if not lmtExt else ' -r'} "
            "--overwrite --quiet"
        ))
    
    return grst


def grs_to_rst(grsRst: str, rst: str, as_cmd: bool | None = None,
               allBands: bool | None = None, dtype: str | None = None,
               nodata: float | int | None = None) -> str:
    """
    Export a GRASS GIS raster to a file (``r.out.gdal``).

    GeoTIFFs are compressed with LZW and a predictor suited to the data type
    (DEFLATE when ``dtype`` is not given).

    Parameters
    ----------
    grsRst : str
        GRASS raster (or imagery group, with ``allBands``).
    rst : str
        Output file: ``.tif``, ``.img`` or ``.gpkg``.
    as_cmd : bool, optional
        If True, run as a shell command instead of through ``pygrass``.
    allBands : bool, optional
        If True, export an imagery group as a multi-band raster
        (pixel-interleaved, with a world file).
    dtype : str, optional
        Output type: GDAL names (``'Byte'``, ``'Int16'``, ``'Float32'``, ...) or
        NumPy-style names (``'uint8'``, ``'int16'``, ...).
    nodata : float or int, optional
        NoData value of the output.

    Returns
    -------
    str
        ``rst``.
    """
    
    from glass.prop.df import grs_rst_drv
    from glass.pys.oss import fprop

    typeref = {
        'Byte'    : int, 'UInt16' : int, 'Int16' : int,
        'CInt16'  : int,
        'UInt32'  : int, 'Int32' : int, 'CInt32' : int,
        'Float32' : float, 'CFloat32' : float,
        'Float64' : float, 'CFloat64' : float,
        'uint16'  : int, 'int16' : int,
        'uint8' : int, 'int8' : int
    }

    sandtype = {
        'Byte'    : 'Byte', 'UInt16' : 'UInt16', 'Int16' : 'Int16',
        'CInt16'  : 'CInt16',
        'UInt32'  : 'UInt32', 'Int32' : 'Int32', 'CInt32' : 'CInt32',
        'Float32' : 'Float32', 'CFloat32' : 'CFloat32',
        'Float64' : 'Float64', 'CFloat64' : 'CFloat64',
        'uint16' : 'UInt16', 'int16' : 'Int16',
        'uint8': 'Byte', 'int8' : 'Int16'
    }

    dtype = sandtype[dtype] if dtype else None

    rtype = typeref[dtype] if dtype else None
    
    rstDrv = grs_rst_drv()
    rstExt = fprop(rst, 'ff')

    predictor = "2" if rtype == int else "3" if rtype \
        == float else None
    
    if not predictor:
        compress = "COMPRESS=DEFLATE"
    else:
        compress = f"COMPRESS=LZW,PREDICTOR={predictor},BIGTIFF=YES"
    
    if not as_cmd:
        from grass.pygrass.modules import Module

        _flags = 'cf' if not allBands else 'f'
        
        m = Module(
            "r.out.gdal", input=grsRst, output=rst,
            format=rstDrv[rstExt], flags=_flags,
            nodata=nodata,
            createopt="INTERLEAVE=PIXEL,TFW=YES" if allBands else \
                compress,
            type=dtype if dtype else None,
            overwrite=True, run_=False, quiet=True
        )
        
        m()
    
    else:
        from glass.pys import execmd
        
        if not allBands:
            opt = f"createopt=\"{compress}\""
        else:
            opt = "createopt=\"INTERLEAVE=PIXEL,TFW=YES\""
        
        flags = [
            '-c' if not allBands else '',
            '-f', '--overwrite', '--quiet'
        ]
        _flags = ' '.join(flags)
        
        rcmd = execmd((
            f"r.out.gdal input={grsRst} output={rst} "
            f"{'' if not dtype else f'type={dtype} '}"
            f"{f'nodata={str(nodata)} ' if nodata != None else ''}"
            f"format={rstDrv[rstExt]} {opt} {_flags}"
        ))
    
    return rst


def grs_to_mask(inRst: str, overwrite: bool | None = None) -> None:
    """
    Set a GRASS GIS raster as the current mask (``r.mask``).

    Parameters
    ----------
    inRst : str
        GRASS raster.
    overwrite : bool, optional
        If True, replace an existing mask.
    """

    ow = True if overwrite else False
    
    from grass.pygrass.modules import Module
    
    m = Module(
        'r.mask', raster=inRst,
        overwrite=ow, quiet=True, run_=False
    )
    
    m()


def saga_to_tif(inFile: str, outFile: str) -> str:
    """
    Convert a SAGA GIS grid to GeoTIFF (``saga_cmd io_gdal 2``).

    Parameters
    ----------
    inFile : str
        SAGA grid (``.sgrd``).
    outFile : str
        Output ``.tif`` file.

    Returns
    -------
    str
        ``outFile``.

    Raises
    ------
    ValueError
        If ``outFile`` is not a ``.tif``.
    """
    
    from glass.pys     import execmd
    from glass.pys.oss import fprop
    
    # Check if outFile is a GeoTiff
    if fprop(outFile, 'ff') != '.tif':
        raise ValueError(
            'Outfile should have GeoTiff format'
        )
    
    outcmd = execmd((
        f"saga_cmd io_gdal 2 -GRIDS {inFile} "
        f"-FILE {outFile}"
    ))
    
    return outFile


def tif_to_grid(inFile: str, outFile: str) -> str:
    """
    Convert a GeoTIFF to a SAGA GIS grid (``saga_cmd io_gdal 0``).

    Parameters
    ----------
    inFile : str
        GeoTIFF.
    outFile : str
        Output SAGA grid (``.sgrd``).

    Returns
    -------
    str
        ``outFile``.
    """
    
    from glass.pys import execmd
    
    outcmd = execmd((
        f"saga_cmd io_gdal 0 -FILES {inFile} "
        f"-GRIDS {outFile}"
    ))
    
    return outFile


def folder_nc_to_tif(inFolder: str, outFolder: str) -> None:
    """
    Convert all netCDF files of a folder to GeoTIFF.

    Each variable with two or more dimensions (other than ``lat``/``lon``) is
    written to ``<file>_<variable>.tif`` (or ``<file>.tif`` if there is only
    one); multi-band outputs are also split into one file per band.

    Parameters
    ----------
    inFolder : str
        Folder with ``.nc`` files.
    outFolder : str
        Output folder.
    """
    
    import netCDF4
    from glass.pys.oss import lst_ff
    from glass.it.rst  import bands_to_rst
    
    # List nc files
    lst_nc = lst_ff(inFolder, file_format='.nc')
    
    # nc to tiff
    for nc in lst_nc:
        # Check the number of images in nc file
        datasets = []
        _nc = netCDF4.Dataset(nc, 'r')
        for v in _nc.variables:
            if v == 'lat' or v == 'lon':
                continue
            lshape = len(_nc.variables[v].shape)
            if lshape >= 2:
                datasets.append(v)
        # if the nc has any raster
        if len(datasets) == 0:
            continue
        # if the nc has only one raster
        elif len(datasets) == 1:
            output = os.path.join(
                outFolder,
                os.path.basename(os.path.splitext(nc)[0]) + '.tif'
            )
            rst_to_rst(nc, output)
            bands_to_rst(output, outFolder)
        # if the nc has more than one raster
        else:
            for dts in datasets:
                output = os.path.join(
                    outFolder,
                    '{orf}_{v}.tif'.format(
                        orf = os.path.basename(os.path.splitext(nc)[0]),
                        v = dts
                    )
                )
                rst_to_rst(
                    'NETCDF:"{n}":{v}'.format(n=nc, v=dts),
                    output
                )
                bands_to_rst(output, outFolder)


"""
Split Raster
"""


def bands_to_rst(inRst: str, outFolder: str) -> None:
    """
    Write each band of a multi-band raster to its own GeoTIFF
    (``<name>_<band>.tif``). Single-band rasters are skipped.

    Parameters
    ----------
    inRst : str
        Multi-band raster.
    outFolder : str
        Output folder.
    """
    
    from glass.prop.rst import get_nodata
    
    rst = gdal.Open(inRst)

    gtrans = rst.GetGeoTransform()
    epsg = rst_epsg(rst)
    
    if rst.RasterCount == 1:
        return
    
    nodata = get_nodata(inRst)
    
    for band in range(rst.RasterCount):
        band += 1
        src_band = rst.GetRasterBand(band)
        if src_band is None:
            continue
        else:
            # Convert to array
            array = np.array(src_band.ReadAsArray())
            bname = os.path.basename(os.path.splitext(inRst)[0])
            obj_to_rst(array, os.path.join(
                outFolder,
                f'{bname}_{str(band)}.tif'
            ), gtrans, epsg, noData=nodata)


def rst_to_tiles(rst: str, n_tiles_x: int, n_tiles_y: int, out_folder: str) -> str:
    """
    Split band 1 of a raster into a grid of tiles.

    Tiles are named ``<name>_<row>_<col><ext>``; the last row and column of
    tiles take the remaining cells.

    Parameters
    ----------
    rst : str
        Raster file.
    n_tiles_x : int
        Number of tiles along X.
    n_tiles_y : int
        Number of tiles along Y.
    out_folder : str
        Output folder.

    Returns
    -------
    str
        ``out_folder``.
    """

    from glass.pys.oss import fprop

    rstprop = fprop(rst, ['fn', 'ff'])
    rstn, rstf = rstprop['filename'], rstprop['fileformat']

    # Open Raster
    img = gdal.Open(rst, gdal.GA_ReadOnly)

    # Get raster Geo Properties
    geotrans = img.GetGeoTransform()

    # Get EPSG
    epsg = rst_epsg(img)

    # Get rows and columns number of original raster
    nrows, ncols = img.RasterYSize, img.RasterXSize

    # Get rows and columns number for the tiles
    tile_rows = int(nrows / n_tiles_y)
    tile_cols = int(ncols / n_tiles_x)

    if tile_rows == nrows / n_tiles_y:
        remain_rows = 0
    else:
        remain_rows = nrows - (tile_rows * n_tiles_y)
    
    if tile_cols == ncols / n_tiles_x:
        remain_cols = 0
    else:
        remain_cols = ncols - (tile_cols * n_tiles_x)
    
    # Create news raster
    rst_num = img.GetRasterBand(1).ReadAsArray()
    nd = img.GetRasterBand(1).GetNoDataValue()

    for tr in range(n_tiles_y):
        if tr + 1 == n_tiles_y:
            __tile_rows = tile_rows + remain_rows
        else:
            __tile_rows = tile_rows
        
        top = geotrans[3] + (geotrans[5] * (tr * tile_rows))

        for tc in range(n_tiles_x):
            if tc + 1 == n_tiles_x:
                __tile_cols = tile_cols + remain_cols
            
            else:
                __tile_cols = tile_cols
            
            left = geotrans[0] + (geotrans[1] * (tc * tile_cols))

            nr = rst_num[
                tr * tile_rows : tr * tile_rows + __tile_rows,
                tc * tile_cols : tc * tile_cols + __tile_cols
            ]

            # New array to file
            fn = f'{rstn}_{str(tr)}_{str(tc)}{rstf}'
            ngt = (
                left, geotrans[1], geotrans[2],
                top, geotrans[4], geotrans[5]
            )
            obj_to_rst(
                nr, os.path.join(out_folder, fn),
                ngt, epsg, noData=nd
            )

    return out_folder


def grsws_to_rst(f: str, outfolder: str, exclude: str | list[str] | None = None) -> None:
    """
    Export all rasters of several GRASS GIS databases to GeoTIFF.

    ``f`` contains GRASS databases (one per sub-folder); for each one a
    sub-folder of ``outfolder`` is created and the rasters of all its
    locations are exported.

    Parameters
    ----------
    f : str
        Folder whose sub-folders are GRASS GIS databases.
    outfolder : str
        Output folder.
    exclude : str or list of str, optional
        Raster names to skip.
    """

    from glass.wenv.grs import grass_session
    from glass.pys      import obj_to_lst
    from glass.pys.oss  import lst_fld, mkdir

    exclude = obj_to_lst(exclude)

    # List Workspaces
    wss = lst_fld(f)

    i = 0
    for ws in wss:
        outf = mkdir(os.path.join(outfolder, os.path.basename(ws)))

        # List locations
        locs = lst_fld(ws, name=True)

        # For each location, export files
        for loc in locs:
            gb = grass_session(ws, loc=loc)

            if not i:
                from glass.prop.grs import list_raster

                i += 1
            
            rsts = list_raster()

            for rst in rsts:
                if exclude and rst in exclude:
                    continue

                grs_to_rst(rst, os.path.join(outf, f"{rst}.tif"))

