"""
Bufering TOOLS
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from osgeo import ogr
    import geopandas as gpd


def gs_buffer(gseries: gpd.GeoSeries, dist: float) -> gpd.GeoSeries:
    """
    Buffer a GeoSeries (resolution 16).

    Parameters
    ----------
    gseries : geopandas.GeoSeries
        Geometries.
    dist : float
        Distance.

    Returns
    -------
    geopandas.GeoSeries
        Buffers.
    """
    
    return gseries.buffer(dist, resolution=16)


def xy_to_buffer(x: float, y: float, radius: float) -> ogr.Geometry:
    """
    Buffer around a point (radius rounded to an integer).

    Parameters
    ----------
    x : float
        X.
    y : float
        Y.
    radius : float
        Radius.

    Returns
    -------
    osgeo.ogr.Geometry
        Polygon.
    """
    
    from glass.gp.gobj import new_pnt
    
    pnt = new_pnt(x, y)
    
    return pnt.Buffer(int(round(float(radius), 0)))


def draw_buffer(geom: ogr.Geometry, radius: float) -> ogr.Geometry:
    """
    Buffer an OGR geometry (radius rounded to an integer).

    Parameters
    ----------
    geom : osgeo.ogr.Geometry
        Geometry.
    radius : float
        Radius.

    Returns
    -------
    osgeo.ogr.Geometry
        Polygon.
    """
    return geom.Buffer(int(round(float(radius), 0)))


def df_buffer_extent(inDf: gpd.GeoDataFrame, inEpsg: int, meterTolerance: float, geomCol: str = "geometry",
                     mantainOriginalGeom: bool | None = None) -> gpd.GeoDataFrame:
    """
    Replace each geometry by its bounding box enlarged by a tolerance.

    Parameters
    ----------
    inDf : geopandas.GeoDataFrame
        Data.
    inEpsg : int
        EPSG code.
    meterTolerance : float
        Tolerance.
    geomCol : str, default "geometry"
        Geometry column.
    mantainOriginalGeom : bool, optional
        Keep the original geometry in a column.

    Returns
    -------
    geopandas.GeoDataFrame
        New data.
    """

    from shapely.geometry import Polygon
    from geopandas        import GeoDataFrame as gdf
    from glass.prop.ext import featext_to_dfcols

    inDf = featext_to_dfcols(inDf, geomCol)

    inDf['minx'] = inDf.minx - meterTolerance
    inDf['miny'] = inDf.miny - meterTolerance
    inDf['maxx'] = inDf.maxx + meterTolerance
    inDf['maxy'] = inDf.maxy + meterTolerance

    # Produce new geometries
    geoms = [Polygon([
        [ext[0], ext[3]], [ext[1], ext[3]],
        [ext[1], ext[2]], [ext[0], ext[2]],
        [ext[0], ext[3]]
    ]) for ext in zip(inDf.minx, inDf.maxx, inDf.miny, inDf.maxy)]

    # Delete uncessary columns
    dropCols = ['minx', 'miny', 'maxx', 'maxy']
    if mantainOriginalGeom:
        inDf.rename(columns={geomCol : 'old_geom'}, inplace=True)
    else:
        dropCols.append(geomCol)
    
    inDf.drop(dropCols, axis=1, inplace=True)

    resDf = gdf(inDf, crs=f'EPSG:{inEpsg}', geometry=geoms)

    return resDf


def geodf_buffer(df: gpd.GeoDataFrame, dist: float, colgeom: str = 'geometry') -> gpd.GeoDataFrame:
    """
    Buffer the geometries of a GeoDataFrame (copy).

    Parameters
    ----------
    df : geopandas.GeoDataFrame
        Data.
    dist : float
        Distance.
    colgeom : str, default 'geometry'
        Geometry column.

    Returns
    -------
    geopandas.GeoDataFrame
        Buffered copy.
    """
    _df = df.copy()

    _df[colgeom] = _df[colgeom].buffer(dist, resolution=16)

    return _df


def geodf_buffer_to_shp(geoDf: gpd.GeoDataFrame, dist: float, outfile: str, colgeom: str = 'geometry') -> str:
    """
    Buffer the geometries of a GeoDataFrame and write them to a file.

    Parameters
    ----------
    geoDf : geopandas.GeoDataFrame
        Data.
    dist : float
        Distance.
    outfile : str
        Output file.
    colgeom : str, default 'geometry'
        Geometry column.

    Returns
    -------
    str
        ``outfile``.
    """
    
    from glass.wt.shp import df_to_shp
    
    __geoDf = geoDf.copy()
    __geoDf["buffer_geom"] = __geoDf[colgeom].buffer(dist, resolution=16)
    
    __geoDf.drop(colgeom, axis=1, inplace=True)
    __geoDf.rename(columns={"buffer_geom" : colgeom}, inplace=True)
    
    df_to_shp(__geoDf, outfile)
    
    return outfile


def ogr_buffer(geom: list | dict | str, radius: float, out_file: str, srs: int | None = None) -> str:
    """
    Buffer geometries and write them to a polygon file.

    Parameters
    ----------
    geom : list, dict or str
        List of OGR geometries, a dict with ``'X'``/``'Y'`` (or a geometry), or
        a vector file.
    radius : float
        Radius.
    out_file : str
        Output file.
    srs : int, optional
        EPSG code of the output.

    Returns
    -------
    str
        ``out_file``.

    Raises
    ------
    ValueError
        If ``geom`` is invalid or the file does not exist.
    """
    
    import os
    from osgeo                   import ogr
    from glass.prj               import def_prj
    from glass.prop.df           import drv_name
    from glass.prop.prj          import sref_from_epsg
    from glass.gp.prox.bfing.obj import draw_buffer
    
    # Create output
    buffer_shp = ogr.GetDriverByName(
        drv_name(out_file)).CreateDataSource(out_file)
    
    buffer_lyr = buffer_shp.CreateLayer(
        os.path.splitext(os.path.basename(out_file))[0],
        sref_from_epsg(srs) if srs else None,
        geom_type=ogr.wkbPolygon
    )
    
    featDefn = buffer_lyr.GetLayerDefn()
    
    if type(geom) == list:
        for g in geom:
            feat = ogr.Feature(featDefn)
            feat.SetGeometry(draw_buffer(g, radius))
            
            buffer_lyr.CreateFeature(feat)
            
            feat = None
        
        buffer_shp.Destroy()
    
    elif type(geom) == dict:
        if 'x' in geom and 'y' in geom:
            X='x'; Y='y'
        elif 'X' in geom and 'Y' in geom:
            X='X'; Y='Y'
        else:
            raise ValueError((
                'Your geom dict has invalid keys. '
                'Please use one of the following combinations: '
                'x, y; '
                'X, Y'
            ))
        
        from glass.gp.gobj import new_pnt
        
        feat = ogr.Feature(featDefn)
        g = new_pnt(geom[X], geom[Y])
        feat.SetGeometry(draw_buffer(g, radius))
        
        buffer_lyr.CreateFeature(feat)
        
        feat = None
        
        buffer_shp.Destroy()
        
        if srs:
            def_prj(out_file, epsg=srs)
    
    elif type(geom) == str:
        # Check if the input is a file
        if os.path.exists(geom):
            inShp = ogr.GetDriverByName(drv_name(geom)).Open(geom, 0)
            
            lyr = inShp.GetLayer()
            for f in lyr:
                g = f.GetGeometryRef()
                
                feat = ogr.Feature(featDefn)
                feat.SetGeometry(draw_buffer(g, radius))
                
                buffer_lyr.CreateFeature(feat)
                
                feat = None
            
            buffer_shp.Destroy()
            inShp.Destroy()
            
            def_prj(out_file, epsg=srs if srs else geom)
            
        else:
            raise ValueError('The given path does not exist')
    
    else:
        raise ValueError('Your geom input is not valid')
    
    return out_file

