"""
Any type of data to raster
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from osgeo import ogr
    import geopandas as gpd


import numpy as np

from osgeo import gdal, osr

"""
Feature Class to Raster
"""

def grsshp_to_grsrst(inshp: str, src: str | int | float | None, outrst: str, cmd: bool | None = None) -> str:
    """
    Rasterize a GRASS GIS vector (``v.to.rast``).

    Parameters
    ----------
    inshp : str
        GRASS vector.
    src : str, int, float or None
        Value source: None or ``'cat'`` (category), a column name, or a constant
        value.
    outrst : str
        Output GRASS raster.
    cmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``outrst``.

    Raises
    ------
    ValueError
        If ``src`` is invalid.
    """

    __use = "cat" if src == None or src == "cat" else "attr" if type(src) == str \
        else "val" if type(src) == int or \
            type(src) == float else None
    
    if not __use:
        raise ValueError('\'source\' parameter value is not valid')
    
    if not cmd:
        from grass.pygrass.modules import Module
            
        m = Module(
            "v.to.rast", input=inshp, output=outrst, use=__use,
            attribute_column=src if __use == "attr" else None,
            value=src if __use == "val" else None,
            overwrite=True, run_=False, quiet=True
        )
            
        m()
    
    else:
        from glass.pys import execmd

        ac_val = "" if __use == "cat" else f" attribute_column={src}" \
            if __use == "attr" else f" val={src}"
            
        rcmd = execmd((
            f"v.to.rast input={inshp} output={outrst} "
            f"use={__use}{ac_val} --overwrite --quiet"
        ))

    return outrst


def shp_to_rst(shp: str, inSource: str | int | float | None, cellsize: float, nodata: int | float, outRaster: str,
               epsg: int | None = None, rst_template: str | None = None, snapRst: str | None = None,
               lyrname: str | None = None, api: str = 'pygdal', rtype: type | None = None,
               dtype: str | None = None) -> str:
    """
    Rasterize a vector file.

    Parameters
    ----------
    shp : str
        Vector file.
    inSource : str, int, float or None
        Column with the values, or a constant value (``gdal``/``grass``);
        ``pygdal`` always burns 1.
    cellsize : float
        Cell size (ignored with ``rst_template`` for ``pygdal``).
    nodata : int or float
        NoData value.
    outRaster : str
        Output raster.
    epsg : int, optional
        EPSG code (from the file by default).
    rst_template : str, optional
        Raster whose grid/extent is used.
    snapRst : str, optional
        Raster to snap to (``pygdal``).
    lyrname : str, optional
        Layer name (``gdal``).
    api : str, default 'pygdal'
        ``'pygdal'``, ``'gdal'``, ``'grass'`` or ``'pygrass'``.
    rtype : type, optional
        ``int`` or ``float``; sets the compression predictor and default type
        (``gdal``).
    dtype : str, optional
        Output GDAL type (e.g. ``'Byte'``).

    Returns
    -------
    str
        ``outRaster``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """
    
    if api == 'pygdal':
        from osgeo         import gdal, ogr
        from glass.prop.df import drv_name
    
        if not epsg:
            from glass.prop.prj import shp_sref

            srs = shp_sref(shp).ExportToWkt()
        else:
            from glass.prop.prj import epsg_to_wkt
            srs = epsg_to_wkt(epsg)
    
        # Get Extent
        dtShp = ogr.GetDriverByName(
            drv_name(shp)).Open(shp, 0)
    
        lyr = dtShp.GetLayer()
    
        if not rst_template:
            if not snapRst:
                x_min, x_max, y_min, y_max = lyr.GetExtent()
                x_res = int((x_max - x_min) / cellsize)
                y_res = int((y_max - y_min) / cellsize)
            
            else:
                from glass.prop.rst import adjust_ext_to_snap
                
                x_min, y_max, y_res, x_res, cellsize = adjust_ext_to_snap(
                    shp, snapRst
                )
    
        else:
            from glass.rd.rst import rst_to_array
        
            img_temp = gdal.Open(rst_template)
            geo_transform = img_temp.GetGeoTransform()
        
            y_res, x_res = rst_to_array(rst_template).shape
    
        # Create output
        dtRst = gdal.GetDriverByName(drv_name(outRaster)).Create(
            outRaster, x_res, y_res, gdal.GDT_Byte
        )
    
        if not rst_template:
            dtRst.SetGeoTransform((x_min, cellsize, 0, y_max, 0, -cellsize))
    
        else:
            dtRst.SetGeoTransform(geo_transform)
        
        dtRst.SetProjection(str(srs))
    
        bnd = dtRst.GetRasterBand(1)
        bnd.SetNoDataValue(nodata)
    
        gdal.RasterizeLayer(dtRst, [1], lyr, burn_values=[1])
    
        del lyr
        dtShp.Destroy()
    
    elif api == "gdal":
        from glass.pys      import execmd
        from glass.prop.df  import drv_name
        from glass.prop.ext import get_ext
        from glass.prop.rst import rst_fullprop

        if rst_template:
            ext, csize, _ = rst_fullprop(rst_template)

            left, right, bottom, top = ext

            cwidth, cheight = csize[0] if not cellsize else cellsize, \
                csize[1] if not cellsize else cellsize 
        
        else:
            left, right, bottom, top = get_ext(shp, geolyr=lyrname)

            cwidth, cheight = cellsize, cellsize

        __use = f"-a {inSource}" if type(inSource) == str else \
            f"-burn {str(inSource)}" if type(inSource) == float \
                or type(inSource) == int else "-burn 1"
        
        lyr = f" -l {lyrname}" if lyrname else ""

        predictor = "1" if not rtype else "2" if rtype==int else \
            "3" if rtype==float else "1"
        
        if not dtype:
            ot = " -ot UInt16" if rtype == int else " -ot Float64"
        
        else:
            ot = f" -ot {dtype}"

        opt = (
            f"-co COMPRESS=LZW -co PREDICTOR={predictor} "
            "-co TILED=YES -co BIGTIFF=IF_NEEDED -co TFW=YES"
        )

        cmd = (
            f"gdal_rasterize -of {drv_name(outRaster)} "
            f"-a_nodata {str(nodata)}{lyr} {__use} "
            f"-te {str(left)} {str(bottom)} {str(right)} {str(top)} "
            f"-tr {str(cwidth)} {str(cheight)} "
            f"{shp} {outRaster} {opt}{ot}"
        )

        rcmd = execmd(cmd)
    
    elif api == 'grass' or api == 'pygrass':
        """
        Use GRASS GIS
        - Start Session
        - Import data
        - Convert
        - Export
        """
        
        import os
        from glass.pys.oss  import fprop
        from glass.wenv.grs import grass_session
        from glass.prop.prj import get_epsg

        # Create GRASS GIS Session
        ws = os.path.dirname(outRaster)
        epsg = get_epsg(shp)

        gbase = grass_session(ws, loc=fprop(outRaster, 'fn'), srs=epsg)

        # Import Packages
        from glass.it.shp   import shp_to_grs
        from glass.it.rst   import grs_to_rst
        from glass.wenv.grs import shp_to_region

        # Shape to GRASS GIS
        gshp = shp_to_grs(shp, asCMD=True)

        # Set Region
        shp_to_region(gshp, cellsize)

        # Convert
        grst = grsshp_to_grsrst(gshp, inSource, f"{gshp}__rst", api="grass")

        # Export
        grs_to_rst(grst, outRaster, as_cmd=True, dtype=dtype)
    
    else:
        raise ValueError(f'API {api} is not available')
    
    return outRaster


def shape_to_rst_wShapeCheck(inShp: str, maxCellNumber: int, desiredCellsizes: float | list[float], outRst: str,
                             inEPSG: int) -> str | None:
    """
    Rasterize a vector file with the first cell size whose raster does not
    exceed a number of cells.

    Parameters
    ----------
    inShp : str
        Vector file.
    maxCellNumber : int
        Maximum number of cells.
    desiredCellsizes : float or list of float
        Cell sizes to try, in order.
    outRst : str
        Output raster.
    inEPSG : int
        EPSG code.

    Returns
    -------
    str or None
        ``outRst``, or None when no cell size fits.

    Raises
    ------
    ValueError
        If ``desiredCellsizes`` is empty.
    """
    
    import os
    from glass.pys      import obj_to_lst
    from glass.prop.rst import rst_shape
    
    desiredCellsizes = obj_to_lst(desiredCellsizes)
    if not desiredCellsizes:
        raise ValueError(
            'desiredCellsizes does not have a valid value'
        )
    
    workspace = os.path.dirname(outRst)
    
    RASTERS = [shp_to_rst(
        inShp, None, cellsize, -1, os.path.join(
            workspace, f'tst_cell_{str(cellsize)}.tif'
        ), inEPSG, api='pygdal'
    ) for cellsize in desiredCellsizes]
    
    tstShape = rst_shape(RASTERS)
    
    for rst in tstShape:
        NCELLS = tstShape[rst][0] * tstShape[rst][1]
        tstShape[rst] = NCELLS
    
    NICE_RASTER = None
    for i in range(len(desiredCellsizes)):
        if tstShape[RASTERS[i]] <= maxCellNumber:
            NICE_RASTER = RASTERS[i]
            break
        
        else:
            continue
    
    if not NICE_RASTER:
        return None
    
    else:
        os.rename(NICE_RASTER, outRst)
        
        for rst in RASTERS:
            if os.path.isfile(rst) and os.path.exists(rst):
                os.remove(rst)
        
        return outRst


"""
Extent to Raster
"""

def ext_to_rst(topLeft: tuple[float, float], btRight: tuple[float, float], outRst: str,
               cellsize: float | None = None, epsg: int | None = None, outEpsg: int | None = None,
               invalidResultAsNull: bool | None = None, rstvalue: int | float | None = None) -> str | None:
    """
    Create a constant raster covering an extent.

    Parameters
    ----------
    topLeft : tuple of float
        (left, top).
    btRight : tuple of float
        (right, bottom).
    outRst : str
        Output raster.
    cellsize : float, optional
        Cell size (10 by default).
    epsg : int, optional
        EPSG code of the extent.
    outEpsg : int, optional
        Reproject the extent to this EPSG first.
    invalidResultAsNull : bool, optional
        Return None instead of raising if the array cannot be created.
    rstvalue : int or float, optional
        Cell value (0 by default).

    Returns
    -------
    str or None
        ``outRst``.
    """
    
    from osgeo import gdal_array

    from glass.prop.df  import drv_name
    from glass.prop.rst import compress_option
    from glass.prop.prj import epsg_to_wkt
    
    left, top     = topLeft
    right, bottom = btRight
    
    cellsize = 10 if not cellsize else cellsize
    
    if outEpsg and epsg and outEpsg != epsg:
        from glass.gp.gobj    import new_pnt
        from glass.gp.gobj    import create_polygon
        from glass.prj.obj import prj_ogrgeom
        
        extGeom = prj_ogrgeom(create_polygon([
            new_pnt(left, top), new_pnt(right, top),
            new_pnt(right, bottom), new_pnt(left, bottom), new_pnt(left, top)
        ]), epsg, outEpsg)

        epsg = outEpsg
        
        left, right, bottom, top = extGeom.GetEnvelope()
    
    if outEpsg and not epsg:
        epsg = outEpsg
    
    # Get row and cols number
    rows = (float(top) - float(bottom)) / cellsize
    cols = (float(right) - float(left)) / cellsize
    
    rows = int(rows) if rows == int(rows) else int(rows) + 1
    cols = int(cols) if cols == int(cols) else int(cols) + 1

    # Get np.dtype
    if type(rstvalue) == int and rstvalue <= 1:
        _dtype = np.byte
    else:
        _dtype = None
    
    if not invalidResultAsNull:
        if not rstvalue:
            narray = np.zeros((rows, cols), dtype=np.byte)
        
        else:
            narray = np.full((rows, cols), rstvalue, dtype=_dtype)
    else:
        try:
            if not rstvalue:
                narray = np.zeros((rows, cols), dtype=np.byte)
            
            else:
                narray = np.full((rows, cols), rstvalue, dtype=_dtype)
        except:
            return None
    
    # Create new Raster
    drv  = drv_name(outRst)
    copt = compress_option(drv)

    if copt:
        img = gdal.GetDriverByName(drv).Create(
            outRst, cols, rows, 1,
            gdal_array.NumericTypeCodeToGDALTypeCode(narray.dtype),
            options=[copt]
        )
    
    else:
        img = gdal.GetDriverByName(drv).Create(
            outRst, cols, rows, 1,
            gdal_array.NumericTypeCodeToGDALTypeCode(narray.dtype)
        )
    
    img.SetGeoTransform((left, cellsize, 0, top, 0, -cellsize))
    
    band = img.GetRasterBand(1)
    
    band.WriteArray(narray)
    
    if epsg:
        img.SetProjection(epsg_to_wkt(epsg))
    
    band.FlushCache()
    
    return outRst


def rstext_to_rst(inrst: str, outrst: str, cellsize: float | None = None, epsg: int | None = None, rstval: int | float | None = None) -> str:
    """
    Create a constant raster covering the extent of another raster.

    Parameters
    ----------
    inrst : str
        Input raster.
    outrst : str
        Output raster.
    cellsize : float, optional
        Cell size (that of ``inrst`` by default).
    epsg : int, optional
        EPSG code (that of ``inrst`` by default).
    rstval : int or float, optional
        Cell value.

    Returns
    -------
    str
        ``outrst``.
    """

    from glass.prop.rst import rst_ext, get_cellsize

    # Get Raster Extent
    left, right, bottom, top = rst_ext(inrst)

    # GET EPSG
    if not epsg:
        from glass.prop.prj import rst_epsg

        epsg = rst_epsg(inrst)
    
    csize = cellsize if cellsize else get_cellsize(inrst)[0]
    
    # Create raster
    ext_to_rst(
        (left, top), (right, bottom), outrst,
        cellsize=csize, epsg=epsg, rstvalue=rstval
    )

    return outrst


def shpext_to_rst(inShp: str | gpd.GeoDataFrame | ogr.Geometry, outRaster: str, cellsize: float | None = None,
                  epsg: int | None = None, invalidResultAsNone: bool | None = None,
                  outEpsg: int | None = None) -> str | None:
    """
    Create a raster covering the extent of a vector file, GeoDataFrame or OGR
    geometry.

    Parameters
    ----------
    inShp : str, geopandas.GeoDataFrame or osgeo.ogr.Geometry
        Input data.
    outRaster : str
        Output raster.
    cellsize : float, optional
        Cell size (10 by default).
    epsg : int, optional
        EPSG code of the input.
    invalidResultAsNone : bool, optional
        Return None instead of raising if the array cannot be created.
    outEpsg : int, optional
        Output EPSG code.

    Returns
    -------
    str or None
        ``outRaster``.
    """
    
    import geopandas as gp
    from glass.prop.ext import get_ext, get_dfext
        
    cellsize = 10 if not cellsize else cellsize

    if not epsg:
        from glass.prop.prj import get_epsg

        _epsg = get_epsg(inShp)
    
    else:
        _epsg = epsg
    
    # Get extent
    if type(inShp) == gp.GeoDataFrame:
        left, right, bottom, top = get_dfext(inShp, 'geometry')
    
    else:
        try:
            left, right, bottom, top = get_ext(inShp)
        except:
            left, right, bottom, top = inShp.GetEnvelope()
    
    return ext_to_rst(
        (left, top), (right, bottom), outRaster,
        cellsize=cellsize, epsg=_epsg, outEpsg=outEpsg,
        invalidResultAsNull=invalidResultAsNone
    )


def geomext_to_rst_wShapeCheck(inGeom: ogr.Geometry, maxCellNumber: int, desiredCellsizes: float | list[float],
                               outRst: str, inEPSG: int) -> str | None:
    """
    Create a raster covering the envelope of a geometry with the first cell size
    that does not exceed a number of cells.

    Parameters
    ----------
    inGeom : osgeo.ogr.Geometry
        Geometry.
    maxCellNumber : int
        Maximum number of cells.
    desiredCellsizes : float or list of float
        Cell sizes to try, in order.
    outRst : str
        Output raster.
    inEPSG : int
        EPSG code.

    Returns
    -------
    str or None
        ``outRst``, or None when no cell size fits.

    Raises
    ------
    ValueError
        If ``desiredCellsizes`` is empty.
    """
    
    from glass.pys import obj_to_lst
    
    desiredCellsizes = obj_to_lst(desiredCellsizes)
    if not desiredCellsizes:
        raise ValueError(
            'desiredCellsizes does not have a valid value'
        )
    
    # Get geom extent
    left, right, bottom, top = inGeom.GetEnvelope()
    
    # Check Rasters Shape for each desired cellsize
    SEL_CELLSIZE = None
    for cellsize in desiredCellsizes:
        # Get Row and Columns Number
        NROWS = int(round((top - bottom) / cellsize, 0))
        NCOLS = int(round((right - left) / cellsize, 0))
        
        NCELLS = NROWS * NCOLS
        
        if NCELLS <= maxCellNumber:
            SEL_CELLSIZE = cellsize
            break
    
    if not SEL_CELLSIZE:
        return None
    
    else:
        shpext_to_rst(
            inGeom, outRst, SEL_CELLSIZE, epsg=inEPSG,
            invalidResultAsNone=True
        )
        
        return outRst



def bands_to_rst(inrst: str, out: str, bname: str | None = None, api: str = 'gdaltranslate') -> list[str]:
    """
    Export each band of a raster to its own GeoTIFF.

    Parameters
    ----------
    inrst : str
        Input raster.
    out : str
        Output folder.
    bname : str, optional
        Prefix of the outputs (``<bname>_<band>.tif``).
    api : str, default 'gdaltranslate'
        Only ``'gdaltranslate'``.

    Returns
    -------
    list of str
        Output rasters.
    """

    import os

    from glass.pys import execmd
    from glass.pys.oss import fprop

    rst = gdal.Open(inrst)

    outrsts = []

    if api == 'gdaltranslate':
        # Get number of bands
        nbands = rst.RasterCount

        # Get outputs base name
        bname = fprop(inrst, 'fn') if not bname else bname

        cmd = (
            "gdal_translate {} {} -b {}"
            "-co COMPRESS=DEFLATE"
        )

        for i in range(nbands):
            oname = f"{bname}_{str(i+1)}.tif"

            orst = os.path.join(out, oname)
            rcmd = execmd(cmd.format(
                inrst, orst,
                str(i+1)
            ))

            outrsts.append(orst)
    
    return outrsts

