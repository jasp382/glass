"""
Properties of circular buffers (centre and radius).
"""

from __future__ import annotations

def get_buffer_radius(bfShp: str, isFile: bool | None = None) -> float:
    """
    Return the radius of a circular buffer polygon.

    The radius is the distance between the centroid and the first vertex.

    Parameters
    ----------
    bfShp : str
        Buffer polygon as WKT, or a vector file with one feature
        (``isFile=True``).
    isFile : bool, optional
        If True, ``bfShp`` is a file path.

    Returns
    -------
    float
        Radius in map units, rounded to an integer value.
    """
    
    from osgeo import ogr
    
    if isFile:
        from glass.prop.df import drv_name

        src = ogr.GetDriverByName(drv_name(bfShp)).Open(bfShp, 0)
    
        bfLyr = src.GetLayer()
    
        feat = bfLyr[0]; geom = feat.GetGeometryRef()
    
    else:
        geom = ogr.CreateGeometryFromWkt(bfShp)
    
    center = geom.Centroid()
    c=0
    for pnt in geom:
        if c==1:
            break
        pnt_aux = pnt
        c+=1
    
    x_center, y_center = (center.GetX(), center.GetY())
    x_aux, y_aux = (pnt_aux.GetX(), pnt_aux.GetY())
    
    dist = (
        (pnt_aux.GetX() - x_center)**2 + (pnt_aux.GetY() - y_center)**2
    )**0.5
    
    del center
    if isFile:
        src.Destroy()
    
    return round(dist, 0)


def bf_prop(buffer_shp: str, epsg_in: int, isFile: bool | None = None) -> dict[str, float]:
    """
    Return the centre and radius of a circular buffer.

    Parameters
    ----------
    buffer_shp : str
        Buffer polygon as WKT, or a vector file (``isFile=True``).
    epsg_in : int
        EPSG code of the buffer. With 4326 the radius is measured in EPSG:3857
        so it is returned in metres.
    isFile : bool, optional
        If True, ``buffer_shp`` is a file path (first feature is used).

    Returns
    -------
    dict
        ``{'X': x_centre, 'Y': y_centre, 'R': radius}``; centre in the buffer
        SRS, radius in metres.
    """
    
    from osgeo import ogr
    from glass.prop.feat import get_cntr_bnd
    
    if isFile:
        from glass.dtt.filter import geom_by_idx
        
        BUFFER_GEOM = ogr.CreateGeometryFromWkt(
            geom_by_idx(buffer_shp, 0)
        )
    
    else:
        BUFFER_GEOM = ogr.CreateGeometryFromWkt(buffer_shp)
    
    # Get x_center, y_center and dist from polygon geometry
    # TODO: Besides 4326, we need to include also the others geographic systems
    if int(epsg_in) == 4326:
        from glass.prj.obj import prj_ogrgeom
        
        BUFFER_GEOM_R = prj_ogrgeom(BUFFER_GEOM, epsg_in, 3857)
    
    else:
        BUFFER_GEOM_R = BUFFER_GEOM
    
    dist   = get_buffer_radius(BUFFER_GEOM_R.ExportToWkt(), isFile=None)
    center = get_cntr_bnd(BUFFER_GEOM, isFile=None)
    
    return {
        'X': center.GetX(), 'Y': center.GetY(), 'R': dist
    }


def getBufferParam(inArea: str | dict | list | tuple, inAreaSRS: int,
                   outSRS: int = 4326) -> tuple:
    """
    Return the centre (in ``outSRS``) and radius of a circular area given in
    several formats.

    Parameters
    ----------
    inArea : str, dict, list or tuple
        A vector file with the buffer polygon; a dict with centre and radius
        (keys ``x/y/r``, ``X/Y/R`` or ``lng/lat/rad``; ``RADIUS``/``radius``
        also accepted); or ``(x, y, radius)``.
    inAreaSRS : int
        EPSG code of ``inArea``.
    outSRS : int, default 4326
        EPSG code of the returned centre.

    Returns
    -------
    tuple
        ``(x_centre, y_centre, radius)``. Values are strings when ``inArea`` is
        a file, or a dict whose centre does not need projecting.

    Raises
    ------
    ValueError
        If the path does not exist or is not a file, the dict keys are not
        recognised, or ``inArea`` has another type.
    """
    
    import os; from osgeo  import ogr
    from glass.gp.gobj   import new_pnt
    from glass.prj.obj import prj_ogrgeom
    
    TYPE = type(inArea)
    
    if TYPE == str:
        # Assuming that inArea is a file
        
        # Check if exists
        if os.path.exists(inArea):
            if os.path.isfile(inArea):
                from glass.dtt.filter import geom_by_idx
                
                # Get Geometry object
                BUFFER_GEOM = geom_by_idx(inArea, 0)
                
                # To outSRS
                if int(inAreaSRS) != outSRS:
                    BUFFER_GEOM = prj_ogrgeom(
                        ogr.CreateGeometryFromWkt(BUFFER_GEOM),
                        inAreaSRS, outSRS
                    ).ExportToWkt()
                
                # Get x_center, y_center and radius
                xyr = bf_prop(BUFFER_GEOM, outSRS, isFile=None)
                x_center, y_center, dist = str(
                    xyr['X']), str(xyr['Y']), str(xyr['R'])
            
            else:
                raise ValueError(
                    'The given path exists but it is not a file'
                )
    
        else:
            raise ValueError('The given path doesn\'t exist')
    
    elif TYPE == dict:
        X = 'x' if 'x' in inArea else 'X' if 'X' in inArea else \
            'lng' if 'lng' in inArea else None
        
        Y = 'y' if 'y' in inArea else 'Y' if 'Y' in inArea else \
            'lat' if 'lat' in inArea else None
        
        R = 'r' if 'r' in inArea else 'R' if 'R' in inArea else \
            'rad' if 'rad' in inArea else 'RADIUS' if 'RADIUS' in inArea \
            else 'radius' if 'radius' in inArea else None
        
        if not X or not Y or not R:
            raise ValueError((
                'The keys used to identify the buffer properties '
                'are not valid! '
                'Please choose one of the following keys groups: '
                'x, y, r; '
                'X, Y, R; '
                'lat, lng, rad'
            ))
        
        else:
            x_center, y_center, dist = (
                str(inArea[X]), str(inArea[Y]), str(inArea[R])
            )
            
            if inAreaSRS != outSRS:
                pnt_wgs = prj_ogrgeom(
                    new_pnt(x_center, y_center), inAreaSRS, outSRS)
                
                x_center, y_center = (pnt_wgs.GetX(), pnt_wgs.GetY())
    
    elif TYPE == list or TYPE == tuple:
        x_center, y_center, dist = inArea
        
        if inAreaSRS != outSRS:
            pnt_wgs = prj_ogrgeom(
                new_pnt(x_center, y_center), inAreaSRS, outSRS
            )
            
            x_center, y_center = (pnt_wgs.GetX(), pnt_wgs.GetY())
    
    else:
        raise ValueError((
            'Please give a valid path to a shapefile or a tuple, dict or '
            'list with the x, y and radius values'
        ))
    
    return x_center, y_center, dist

