"""
Raster to Feature Class
"""

from __future__ import annotations

def rst_to_polyg(inRst: str, outShp: str, rstColumn: str | None = None, api: str = 'gdal', epsg: int | None = None) -> str:
    """
    Convert a raster to polygons.

    Parameters
    ----------
    inRst : str
        Raster file or GRASS raster.
    outShp : str
        Output file or GRASS vector.
    rstColumn : str, optional
        Value column (GRASS; ``'value'``).
    api : str, default 'gdal'
        ``'gdal'``, ``'qgis'``, ``'pygrass'`` or ``'grass'``.
    epsg : int, optional
        EPSG code (required for ``gdal``).

    Returns
    -------
    str
        ``outShp``.

    Raises
    ------
    ValueError
        If ``api`` is unknown or ``epsg`` is missing for ``gdal``.
    """
    
    if api == 'gdal':
        if not epsg:
            raise ValueError((
                'Using GDAL, you must specify the EPSG CODE of the '
                'Spatial Reference System of input raster.'
            ))
        
        from osgeo import gdal, ogr, osr
        from glass.prop.df import drv_name
        from glass.pys.oss import fprop
        
        src = gdal.Open(inRst)
        bnd = src.GetRasterBand(1)
        
        output = ogr.GetDriverByName(drv_name(outShp)).CreateDataSource(outShp)
        
        srs = osr.SpatialReference()
        srs.ImportFromEPSG(epsg)
        
        lyr = output.CreateLayer(fprop(outShp, 'fn', forceLower=True), srs)
        
        lyr.CreateField(ogr.FieldDefn('VALUE', ogr.OFTInteger))
        gdal.Polygonize(bnd, None, lyr, 0, [], callback=None)
        
        output.Destroy()
    
    elif api == 'qgis':
        import processing
        
        processing.runalg(
            "gdalogr:polygonize", inRst, "value", outShp
        )
    
    elif api == 'pygrass':
        from grass.pygrass.modules import Module
        
        rstField = "value" if not rstColumn else rstColumn
        
        rtop = Module(
            "r.to.vect", input=inRst, output=outShp, type="area",
            column=rstField, overwrite=True, run_=False, quiet=True
        )
        rtop()
    
    elif api == 'grass':
        from glass.pys import execmd
        
        rstField = "value" if not rstColumn else rstColumn
        
        rcmd = execmd((
            f"r.to.vect input={inRst} output={outShp} "
            f"type=area column={rstField} "
            "--overwrite --quiet"
        ))
    
    else:
        raise ValueError(f'Sorry, API {api} is not available')
    
    return outShp


def rst_to_pnt(in_rst: str, out_pnt: str, outcol: str = "gridcode", api: str = 'pandas') -> str:
    """
    Convert raster cells to points.

    Parameters
    ----------
    in_rst : str
        Raster file or GRASS raster.
    out_pnt : str
        Output file or GRASS vector.
    outcol : str, default "gridcode"
        Value column (GRASS).
    api : str, default 'pandas'
        ``'pandas'``, ``'pygrass'`` or ``'grass'``.

    Returns
    -------
    str
        ``out_pnt``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """

    api = 'pandas' if not api else api

    if api == 'pandas':
        from glass.wt.shp import df_to_shp
        from glass.rd.rst import rst_to_geodf

        gdf = rst_to_geodf(in_rst)

        df_to_shp(gdf, out_pnt)
    
    elif api == 'pygrass':
        from grass.pygrass.modules import Module
        
        rstcol = "value" if not outcol else outcol
        
        rtop = Module(
            "r.to.vect", input=in_rst, output=out_pnt, type="point",
            column=rstcol, overwrite=True, run_=False, quiet=True
        )
        rtop()
    
    elif api == 'grass':
        from glass.pys import execmd
        
        rstcol = "value" if not outcol else outcol
        
        rcmd = execmd((
            f"r.to.vect input={in_rst} output={out_pnt} type=point "
            f"column={rstcol} "
            "--overwrite --quiet"
        ))
    
    else:
        raise ValueError(f'API {api} is not available')

    return out_pnt


def rsts_to_shps(rstfolder: str, outfolder: str, rsttemplate: str) -> str:
    """
    Convert every GeoTIFF of a folder to a polygon shapefile with GRASS GIS.

    Parameters
    ----------
    rstfolder : str
        Folder with rasters.
    outfolder : str
        Output folder.
    rsttemplate : str
        Raster defining the GRASS location.

    Returns
    -------
    str
        ``outfolder``.
    """

    import os
    from glass.pys.oss  import lst_ff, fprop
    from glass.wenv.grs import grass_session

    # List Raster Files
    rsts = lst_ff(rstfolder, file_format='tif')

    # Start GRASS GIS Session
    loc='convrst'
    grsbase = grass_session(outfolder, loc=loc, srs=rsttemplate)

    from glass.it.rst import rst_to_grs
    from glass.it.shp import grs_to_shp

    for rst in rsts:
        grs_rst = rst_to_grs(rst, fprop(rst, 'fn'), as_cmd=True)

        # to polygon
        grs_shp = rst_to_polyg(
            grs_rst, f"{grs_rst}_shp",
            rstColumn="value", api='grass'
        )

        grs_to_shp(grs_shp, os.path.join(
            outfolder, f'{grs_rst}.shp'
        ), 'area')
    
    return outfolder

