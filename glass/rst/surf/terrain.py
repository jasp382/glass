"""
Terrain Modelling Tools
"""

from __future__ import annotations

import os

def ob_ref_rst(ref: str, folder: str, cellsize: float | None = None) -> str:
    """
    Return a reference raster: the input if it is a raster, or a rasterisation
    of a vector file.

    Parameters
    ----------
    ref : str
        Raster or vector file.
    folder : str
        Folder for ``ref_raster.tif``.
    cellsize : float, optional
        Cell size (10).

    Returns
    -------
    str
        Reference raster.

    Raises
    ------
    ValueError
        If ``ref`` has an unsupported format.
    """

    from glass.prop.df import is_rst, is_shp

    # Check if refRaster is really a Raster
    isRst = is_rst(ref)

    if not isRst:
        if not is_shp(ref):
            raise ValueError((
                'Extent Template File has an invalid file format. '
                'Please give a file with one of the following extensions: '
                'shp, gml, json, kml, tif or img'
            ))
        else:
            # We have a shapefile
            # Convert it to Raster
            from glass.dtt.rst.torst import shp_to_rst

            ref_rst = shp_to_rst(
                ref, None, 10 if not cellsize else cellsize,
                -1, os.path.join(folder, 'ref_raster.tif'), api='pygdal'
            )

            return ref_rst
    else:
        return ref


def make_dem(data: str, field: str, output: str, hardclip: str, method: str = "IDW", cell_size: float | None = None,
             mask: str | None = None) -> str:
    """
    Create a DEM by interpolating points or contours (GRASS GIS).

    Parameters
    ----------
    data : str
        Points or contour lines.
    field : str
        Elevation column.
    output : str
        Output raster.
    hardclip : str
        Raster or vector defining the extent (and grid).
    method : str, default "IDW"
        ``'IDW'``, ``'BSPLINE'``, ``'SPLINE'`` or ``'CONTOUR'``.
    cell_size : float, optional
        Cell size (when ``hardclip`` is a vector).
    mask : str, optional
        Mask raster/vector.

    Returns
    -------
    str
        ``output``.

    Raises
    ------
    ValueError
        If the EPSG code or extent cannot be found.
    """

    from glass.pys.oss       import fprop, mkdir
    from glass.pys.tm        import now_as_str
    from glass.wenv.grs      import grass_session
    from glass.prop.prj      import get_epsg
    from glass.prop.df       import is_rst, is_shp
    from glass.prop.rst      import rst_fullprop
    from glass.prop.shp      import get_ext
    from glass.dtt.rst.torst import shpext_to_rst
    from glass.wt.rst        import rst_from_origin

    gws, loc = mkdir(os.path.join(
        os.path.dirname(output),
        now_as_str(utc=True)
    ), overwrite=True), 'dem_loc'
    
    # Get EPSG From Data
    epsg = get_epsg(data)
    if not epsg:
        raise ValueError(f'Cannot get EPSG code of your data file ({data})')
    
    # Get GeoTransform of the hardclip
    irst, ishp = is_rst(hardclip), is_shp(hardclip)

    if irst and not ishp:
        ext, cellsize, shape = rst_fullprop(hardclip)

        if cell_size:
            cellsize = (cell_size, -cell_size)
        
    elif not irst and ishp:
        ext = get_ext(hardclip)

        cellsize = (
            cell_size if cell_size else 10,
            -cell_size if cell_size else -10
        )

        lnhs = (ext[3] - ext[2]) / abs(cellsize[1])
        cols = (ext[1] - ext[0]) / abs(cellsize[0])

        shape = (
            lnhs if round(lnhs, 0) == lnhs else int(round(lnhs, 0) + 1),
            cols if round(cols, 0) == cols else int(round(cols, 0) + 1)
        )
        
    else:
        # Assuming we have a GeoDatabase
        raise ValueError((
            'Assuming hardclip is a GeoDatabase. '
            'This method is not prepared for that'
        ))
    
    # Know if data geometry are points
    if method == 'BSPLINE' or method == 'SPLINE':
        from glass.prop.shp import get_gtype

        data_gtype = get_gtype(data, gisApi='ogr')
    
    # Create GRASS GIS Location
    gb = grass_session(gws, loc=loc, srs=epsg)

    # Get Initial DEM Extent Raster
    refrst = shpext_to_rst(data, os.path.join(
        gws, loc,
        f"ref_{fprop(data, 'fn')}.tif"
    ), cellsize=cellsize[0], epsg=epsg)

    # Get Final DEM Extent Raster
    cliprst = rst_from_origin(
        (ext[0], ext[3]), shape, cellsize,
        os.path.join(gws, loc, "hardclip.tif"),
        epsg
    )
    
    # IMPORT GRASS GIS MODULES #
    from glass.it.rst   import rst_to_grs, grs_to_rst
    from glass.it.shp   import shp_to_grs
    from glass.wenv.grs import rst_to_region
    
    # Configure region
    grsref  = rst_to_grs(refrst, as_cmd=True)
    grsclip = rst_to_grs(cliprst, as_cmd=True)
    rst_to_region(grsref)
    
    # Convert elevation "data" to GRASS Vector
    elv = shp_to_grs(data)
    
    oname = fprop(output, 'fn', forceLower=True)
    
    if method == "BSPLINE":
        from glass.rst.itp.grs import bspline

        # Convert to points if necessary
        if data_gtype != 'POINT' and data_gtype != 'MULTIPOINT':
            from glass.gp.cnv.grs import feat_vertex_to_pnt

            elev_pnt = feat_vertex_to_pnt(elv, "elev_pnt", nodes=None)
        else:
            elev_pnt = elv
        
        outRst = bspline(elev_pnt, field, oname, mway='bicubic', lyrN=1, asCMD=True)
    
    elif method == "SPLINE":
        from glass.rst.itp.grs import surfrst

        # Convert to points if necessary
        if data_gtype != 'POINT' and data_gtype != 'MULTIPOINT':
            from glass.gp.cnv.grs import feat_vertex_to_pnt
            elev_pnt = feat_vertex_to_pnt(elv, "elev_pnt", nodes=None)
        else:
            elev_pnt = elv
        
        outRst = surfrst(elev_pnt, field, oname, lyrN=1, ascmd=True)
    
    elif method == "CONTOUR":
        from glass.dtt.rst.torst import grsshp_to_grsrst as shp_to_rst
        from glass.rst.itp.grs   import surfcontour
        
        # Apply mask if mask
        if mask:
            from glass.it.rst import grs_to_mask, rst_to_grs
            
            rst_mask = rst_to_grs(mask, as_cmd=True)
            grs_to_mask(rst_mask)
        
        # Elevation (GRASS Vector) to Raster
        elevRst = shp_to_rst(elv, field, 'rst_elevation')
        
        # Run Interpolator
        outRst = surfcontour(elevRst, oname, ascmd=True)
    
    elif method == "IDW":
        from glass.rst.itp.grs   import ridw
        from glass.rst.alg       import grsrstcalc
        from glass.dtt.rst.torst import grsshp_to_grsrst
        
        # Elevation (GRASS Vector) to Raster
        elevRst = grsshp_to_grsrst(elv, field, 'rst_elevation')
        # Multiply cells values by 100 000.0
        grsrstcalc('int(rst_elevation * 100000)', 'rst_elev_int')
        # Run IDW to generate the new DEM
        ridw('rst_elev_int', 'dem_int', numberPoints=15)
        # DEM to Float
        outRst = grsrstcalc('dem_int / 100000.0', oname)
    
    # Set final extent
    rst_to_region(grsclip)
    
    # Export DEM to a file outside GRASS Workspace
    
    return grs_to_rst(outRst, output, dtype="Float64")


def thrd_dem(countours_folder: str, ref_folder: str, dem_folder: str, attr: str, refFormat: str = '.tif',
             countoursFormat: str = '.shp', demFormat: str = '.tif', cellsize: float = 10,
             masksFolder: str | None = None, masksFormat: str = '.tif', method: str = "COUNTOURS") -> None:
    """
    Run :func:`make_dem` in parallel for every contour file, pairing each with
    the reference (and mask) file with the same id (``name_<id>``).

    Parameters
    ----------
    countours_folder : str
        Folder with contour files.
    ref_folder : str
        Folder with reference rasters.
    dem_folder : str
        Output folder.
    attr : str
        Elevation column.
    refFormat : str, default '.tif'
        Extension of the references.
    countoursFormat : str, default '.shp'
        Extension of the contours.
    demFormat : str, default '.tif'
        Output extension.
    cellsize : float, default 10
        Cell size.
    masksFolder : str, optional
        Folder with masks.
    masksFormat : str, default '.tif'
        Extension of the masks.
    method : str, default "COUNTOURS"
        Unused (contours are always used).
    """

    import os
    import multiprocessing  as mp
    import pandas           as pd
    from glass.pys.oss      import cpu_cores, lst_ff, mkdir
    from glass.pd.split import df_split

    # List Ref Files
    ref = [[
        int(l.split('.')[0].split('_')[-1]), l 
    ] for l in lst_ff(
        ref_folder, file_format=refFormat, rfilename=True
    )]

    # List Countours Files
    countours = [[
        int(c.split('.')[0].split('_')[-1]), c
    ] for c in lst_ff(
        countours_folder, file_format=countoursFormat, rfilename=True
    )]
    
    # List masks if necessary
    masks = None if not masksFolder else [[
        int(m.split('.')[0].split('_')[-1]), m
    ] for m in lst_ff(
        masksFolder, file_format=masksFormat, rfilename=True
    )]

    # Produce DataFrame to better mapping
    df  = pd.DataFrame(ref, columns=['fid', 'ref'])
    jdf = pd.DataFrame(countours, columns=['jfid', 'countours'])
    df  = df.merge(jdf, how='left', left_on='fid', right_on='jfid')
    
    # Add masks meta to df
    if masksFolder:
        mdf = pd.DataFrame(masks, columns=['mfid', 'masks'])
        df = df.merge(mdf, how='left', left_on='fid', right_on='mfid')

    # List DEMs already produced
    dems = lst_ff(dem_folder, file_format=demFormat, rfilename=True)
    
    # Delete rows when dem already exists
    def check_dem_exists(row):
        # Get DEM name
        dem_f = f'dem_{str(row.fid)}{demFormat}'
        
        row['exists'] = 1 if dem_f in dems else 0
        
        return row
    
    df = df.apply(lambda x: check_dem_exists(x), axis=1)
    df = df[df.exists == 0]

    # Split Dfs
    n_cpu = cpu_cores()
    dfs   = df_split(df, n_cpu) 

    # Function to produce DEM
    def prod_dem(_df):
        for idx, row in _df.iterrows():
            # Get DEM name
            dem_f = f'dem_{str(row.fid)}{demFormat}'

            # Get GRASS GIS Workspace
            gw = mkdir(os.path.join(
                ref_folder, f'gw_{str(row.fid)}'
            ), overwrite=True)
            
            # Get mask
            msk = None if not masksFolder else None if pd.isna(row.masks)\
                else os.path.join(masksFolder, row.masks)

            # Produce DEM
            make_dem(gw, os.path.join(countours_folder, row.countours),
                attr, os.path.join(dem_folder, dem_f),
                os.path.join(ref_folder, row.ref),
                method="CONTOUR", cell_size=cellsize, mask=msk
            )
    
    # Produce DEM
    thrds = [mp.Process(
        target=prod_dem, name=f'th-{str(i+1)}',
        args=(dfs[i],)
    ) for i in range(len(dfs))]

    for t in thrds:
        t.start()
    
    for t in thrds:
        t.join()



def geomorphometry(dem: str, out: str, meth: str = 'geomorphon') -> str:
    """
    Landform classification of a DEM with geomorphons or ``r.param.scale``,
    handling the GRASS session.

    Parameters
    ----------
    dem : str
        DEM raster.
    out : str
        Output raster.
    meth : str, default 'geomorphon'
        ``'geomorphon'`` or ``'paramscale'``.

    Returns
    -------
    str
        ``out``.
    """

    from glass.rst.surf.grs import paramscale, geomorphon
    from glass.pys.oss      import fprop
    from glass.pys.tm       import now_as_str
    from glass.wenv.grs     import grass_session
    from glass.it.rst       import rst_to_grs, grs_to_rst

    meths = ['geomorphon', 'paramscale']

    meth = 'geomorphon' if meth not in meths else meth

    ws, loc = os.path.dirname(out), now_as_str(utc=True)

    # Create GRASS GIS session
    gb = grass_session(ws, loc=loc, srs=dem)

    # import dem
    gdem = rst_to_grs(dem)

    # calculate geomorphometry
    if meth == 'geomorphon':
        search = 36
        skip = 0 #6
        flat = 1 #12
        gout = geomorphon(
            gdem, fprop(out, 'fn'),
            search, skip, flat, ascmd=True
        )
    
    else:
        gout = paramscale(gdem, 33, fprop(out, 'fn'), ascmd=True)
    
    grs_to_rst(gout, out, as_cmd=True, dtype='Int16', nodata=-1)

    return out

