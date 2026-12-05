"""
Bufering TOOLS
"""

from __future__ import annotations

"""
Memory Based
"""


def _buffer(inShp: str, radius: float | str, outShp: str, api: str = 'geopandas', dissolve: bool | None = None,
            geom_type: str | None = None, lyrn: int = 1) -> str:
    """
    Buffer the features of a layer.

    Parameters
    ----------
    inShp : str
        Input file or GRASS vector.
    radius : float or str
        Distance, or a distance column (SAGA/GRASS).
    outShp : str
        Output.
    api : str, default 'geopandas'
        ``'geopandas'``, ``'saga'``, ``'grass'`` or ``'pygrass'``.
    dissolve : bool, optional
        Dissolve overlapping buffers.
    geom_type : str, optional
        Feature type (required for ``pygrass``).
    lyrn : int, default 1
        GRASS layer.

    Returns
    -------
    str
        ``outShp``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """
    
    if api == 'geopandas':
        from glass.rd.shp            import shp_to_obj
        from glass.gp.prox.bfing.obj import geodf_buffer_to_shp
    
        geoDf_ = shp_to_obj(inShp)
    
        geodf_buffer_to_shp(geoDf_, radius, outShp)
    
    elif api == 'saga':
        """
        A vector based buffer construction partly based on the method supposed by
        Dong et al. 2003. 
        """
        
        from glass.pys import execmd
        
        distIsField = True if type(radius) == str else None
        distOption  = "-DIST_FIELD_DEFAULT" if not distIsField else \
            "-DIST_FIELD"
        
        diss="0" if not dissolve else "1"
        
        outcmd = execmd((
            f"saga_cmd shapes_tools 18 -SHAPES {inShp} "
            f"-BUFFER {outShp} {distOption} "
            f"{str(radius)} -DISSOLVE {diss}"
        ))
    
    elif api=='pygrass':
        from grass.pygrass.modules import Module
        
        if not geom_type:
            raise ValueError((
                'geom_type parameter must have a value when using '
                'pygrass API'
            ))
        
        _flags = 't' if not dissolve else ''
        lyrn = 1 if not lyrn else lyrn
        
        bf = Module(
            "v.buffer", input=inShp, type=geom_type,
            distance=radius if type(radius) != str else None,
            column=radius if type(radius) == str else None,
            flags=_flags, output=outShp, layer=lyrn,
            overwrite=True, run_=False, quiet=True
        )
        
        bf()
    
    elif api == 'grass':
        from glass.pys import execmd

        lyrn = "1" if not lyrn else str(lyrn)

        pdist = "column" if type(radius) == str else "distance"
        _t = '' if dissolve else ' -t'
        
        rcmd = execmd((
            f"v.buffer input={inShp} type={geom_type} "
            f"layer={lyrn} {pdist}={str(radius)} "
            f"output={outShp}{_t} --overwrite --quiet"
        ))
    
    else:
        raise ValueError(f"{api} is not available!")
    
    return outShp


"""
Buffers based on extent
"""

def buffer_ext(inShp: str, meterTolerance: float, outShp: str, inEpsg: int | None = None) -> str:
    """
    Replace each geometry by its bounding box enlarged by a tolerance.

    Parameters
    ----------
    inShp : str
        Input file.
    meterTolerance : float
        Tolerance.
    outShp : str
        Output file.
    inEpsg : int, optional
        EPSG code (from the file by default).

    Returns
    -------
    str
        ``outShp``.
    """
    
    from glass.rd.shp            import shp_to_obj
    from glass.wt.shp            import df_to_shp
    from glass.gp.prox.bfing.obj import df_buffer_extent
    from glass.prop.prj          import shp_epsg
    
    inDf = shp_to_obj(inShp)

    epsg = shp_epsg(inShp) if not inEpsg else inEpsg
    
    result = df_buffer_extent(inDf, epsg, meterTolerance)
    
    return df_to_shp(result, outShp)


def buffer_shpFolder(inFolder: str, outFolder: str, dist_or_field: float | str, fc_format: str = '.shp', __api: str = 'ogr') -> None:
    """
    Buffer every file of a folder with :func:`_buffer`.

    Parameters
    ----------
    inFolder : str
        Input folder.
    outFolder : str
        Output folder.
    dist_or_field : float or str
        Distance or distance column.
    fc_format : str, default '.shp'
        Extension of the files.
    __api : str, default 'ogr'
        API passed to :func:`_buffer`.
    """
    
    import os; from glass.pys.oss import lst_ff
    
    lst_fc = lst_ff(inFolder, file_format=fc_format)
    
    for fc in lst_fc:
        _buffer(
            fc, dist_or_field, os.path.join(outFolder, os.path.basename(fc)),
            api=__api 
        )


def dic_buffer_array_to_shp(arrayBf: list[dict], outShp: str, epsg: int, fields: dict[str, int] | None = None) -> str:
    """
    Write buffers described by dicts (``X``, ``Y``, ``RADIUS`` and attributes)
    to a polygon file.

    Parameters
    ----------
    arrayBf : list of dict
        Buffers.
    outShp : str
        Output file.
    epsg : int
        EPSG code.
    fields : dict of {str: int}, optional
        Attribute -> OGR type.

    Returns
    -------
    str
        ``outShp``.
    """
    
    import os
    from osgeo                   import ogr
    from glass.prop.df           import drv_name
    from glass.prop.prj          import sref_from_epsg
    from glass.gp.prox.bfing.obj import xy_to_buffer
    
    # Get SRS for output
    srs = sref_from_epsg(epsg)
    
    # Create output DataSource and Layer
    outData = ogr.GetDriverByName(
        drv_name(outShp)).CreateDataSource(outShp)
    
    lyr = outData.CreateLayer(
        os.path.splitext(os.path.basename(outShp))[0],
        srs, geom_type=ogr.wkbPolygon
    )
    
    # Create fields
    if fields:
        from glass.tbl.lyr import fields_to_lyr
        
        fields_to_lyr(lyr, fields)
    
    lyrDefn = lyr.GetLayerDefn()
    for _buffer in arrayBf:
        newFeat = ogr.Feature(lyrDefn)
        
        geom = xy_to_buffer(_buffer["X"], _buffer["Y"], _buffer["RADIUS"])
        
        newFeat.SetGeometry(geom)
        
        for field in fields:
            if field in _buffer.keys():
                newFeat.SetField(field, _buffer[field])
        
        lyr.CreateFeature(newFeat)
        
        newFeat.Destroy()
    
    del lyrDefn
    outData.Destroy()
    
    return outShp


def get_sub_buffers(x: float, y: float, radius: float) -> list[dict]:
    """
    Eight half-radius buffers centred in each cardinal and intercardinal
    direction around a point.

    Parameters
    ----------
    x : float
        X.
    y : float
        Y.
    radius : float
        Radius of the main buffer.

    Returns
    -------
    list of dict
        Dicts with ``X``, ``Y``, ``RADIUS`` and ``cardeal``.
    """
    
    sub_buf = ['north', 'northeast', 'east', 'southeast',
               'south', 'southwest', 'west', 'northwest']
    
    lstSubBuffer = []
    
    for cardeal in sub_buf:
        if cardeal == 'north':
            _y = y + (radius / 2)
        
        elif cardeal == 'northeast' or cardeal == 'northwest':
            _y =  y + ((radius)**2 / 8.0)**0.5
        
        elif cardeal == 'south':
            _y = y - (radius / 2)
        
        elif cardeal == 'southwest' or cardeal == 'southeast':
            _y = y - ((radius)**2 / 8.0)**0.5
        
        else:
            _y = y
        
        if cardeal == 'west':
            _x = x - (radius / 2)
        
        elif cardeal == 'southwest' or cardeal == 'northwest':
            _x = x - ((radius)**2 / 8.0)**0.5
        
        elif cardeal == 'east':
            _x = x + (radius / 2)
        
        elif cardeal == 'southeast' or cardeal == 'northeast':
            _x = x + ((radius)**2 / 8.0)**0.5
        
        else:
            _x = x
        
        lstSubBuffer.append({
            'X' : _x, 'Y' : _y,
            'RADIUS' : radius / 2,
            'cardeal' : cardeal
        })
    
    return lstSubBuffer



def cheese_buffer(inshp: str, dist: float, angles_int: float, outshp: str, epsg: int | None = None,
                  regbuffer: str | None = None, precheese: str | None = None, uniqueid: str | None = 'sliceid',
                  areaf: str | None = None, shpid: str | None = None) -> str:
    """
    Buffer each feature and cut the buffer into angular slices (directions).

    Parameters
    ----------
    inshp : str
        Input file.
    dist : float
        Buffer distance.
    angles_int : float
        Angle of each slice, in degrees.
    outshp : str
        Output file.
    epsg : int, optional
        EPSG code (from the file by default).
    regbuffer : str, optional
        Also write the plain buffers.
    precheese : str, optional
        Also write the slice polygons before clipping.
    uniqueid : str or None, default 'sliceid'
        Output column ``<feature>__<direction>``.
    areaf : str, optional
        Output area column.
    shpid : str, optional
        Feature id column (an id is created if omitted).

    Returns
    -------
    str
        ``outshp``.
    """

    import numpy                 as np
    import geopandas             as gp
    from glass.gp.prox.bfing.obj import geodf_buffer
    from glass.gp.gobj              import create_polygon
    from glass.rd.shp            import shp_to_obj
    from glass.wt.shp            import df_to_shp
    from glass.dtt.pd.dagg       import col_listwlist_to_row
    from glass.dtt.mge.pd        import merge_df
    from glass.it.pd             import df_to_geodf

    if not epsg:
        from glass.prop.prj import get_epsg

        epsg = get_epsg(inshp)


    def run_cheese_buffer(r, _featid):
        multipoly = []
    
        minangle = 0
        maxangle = angles_int
    
        while maxangle <= 360:
            coords = [(r.x, r.y)]
            for i in range(minangle, maxangle + 1):
                y = r.y + ((r.dist + dist) * np.cos(np.radians(i)))
                x = r.x + ((r.dist + dist) * np.sin(np.radians(i)))
    
                coords.append((x, y))
        
            coords.append((r.x, r.y))   

            try:
                poly = create_polygon(coords, api='shapely')
            except:
                print(r[_featid])
                print(f"{str(minangle)}-{str(maxangle)}")

                print(coords)
                poly = create_polygon(coords, api='shapely')
        
            multipoly.append([r[_featid], poly, f"{str(minangle)}-{str(maxangle)}"])
        
            minangle += angles_int
            maxangle += angles_int
    
        r["geoms"] = multipoly
    
        return r
    
    featid = 'featid' if not shpid else shpid
    
    pdf = shp_to_obj(inshp)

    # Get Regular Buffer
    rbf = geodf_buffer(pdf, dist)

    if not shpid:
        rbf['ofeatid'] = rbf.index
    
    else:
        rbf.rename(columns={shpid: 'ofeatid'}, inplace=True)
    
    if not shpid:
        pdf[featid] = pdf.index

    # Save original polygons
    odf = pdf.copy()

    # Get Cheese buffer
    s = pdf.geometry

    t = gp.GeoSeries(gp.points_from_xy(
        s.envelope.bounds.maxx,
        s.envelope.bounds.maxy
    ), crs=epsg)

    pdf["dist"] = s.envelope.centroid.distance(t)

    pdf['x'] = s.envelope.centroid.x
    pdf['y'] = s.envelope.centroid.y

    pdf = pdf.apply(lambda x: run_cheese_buffer(x, featid), axis=1)

    pdf.drop(["x", "y", "geometry"], axis=1, inplace=True)

    pdf = col_listwlist_to_row(
        pdf, "geoms", ["ofid", "geom", "direction"],
        geomcol="geom", epsg=epsg
    )

    # Save regular buffer
    if regbuffer:
        df_to_shp(rbf, regbuffer)

    # Save pre-cheese buffer
    if precheese:
        df_to_shp(pdf, precheese)
    
    # Get final buffer 
    # by intersecting pre-cheese and regular buffer
    dfs = []
    for i, row in odf.iterrows():
        # Get slices
        slices = pdf[pdf.ofid == row[featid]]
    
        # Get regular buffer
        regbf = rbf[rbf.ofeatid == row[featid]]
        regbf = regbf.to_dict(orient="records")
    
        bfgeom = regbf[0]["geometry"]
    
        # Get Intersection
        slices["geometry"] = slices.geom.intersection(bfgeom)
    
        dfs.append(slices)
    
    # Merge all dataframes
    fdf = merge_df(dfs)
    fdf = df_to_geodf(fdf, 'geometry', epsg)

    # Remove features with area == 0
    fdf = fdf[fdf.geometry.area > 0]

    fdf.reset_index(inplace=True)

    fdf.drop(['geom', 'ofid'], axis=1, inplace=True)

    # Get Features UNIQUE IDENTIFIER
    if uniqueid:
        fdf[uniqueid] = fdf[featid].astype(str) + '__' + fdf['direction']

    # Return Area in SQUARE METERS
    if areaf:
        fdf[areaf] = fdf.geometry.area

    df_to_shp(fdf, outshp)

    return outshp

