"""
Extent of geographic files and GeoDataFrames.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd


import os


def get_ext(ingeo: str, oepsg: int | None = None, geolyr: str | None = None) -> list[float] | None:
    """
    Return the extent of a raster or vector file.

    Parameters
    ----------
    ingeo : str
        Raster or vector file. For a File Geodatabase layer, use
        ``.../data.gdb/layer`` or pass ``geolyr``.
    oepsg : int, optional
        EPSG code to project the extent corners to.
    geolyr : str, optional
        Layer name in multi-layer sources.

    Returns
    -------
    list of float or None
        ``[left, right, bottom, top]``, or None if ``ingeo`` is not a
        recognised geographic file.

    Raises
    ------
    ValueError
        If ``oepsg`` is given but the SRS of the input cannot be read.
    """
    
    from glass.prop.df import is_rst, is_shp

    ishp, irst = is_shp(ingeo), is_rst(ingeo)
    
    if irst and not ishp:
        from glass.prop.rst import rst_ext as gext

        isrc = ingeo
    
    elif not irst and ishp:
        from glass.prop.shp import get_ext as gext

        isrc = ingeo
        
    else:
        # Probabily, we have a geodatabase
        if '.gdb' in ingeo and not geolyr:
            from glass.prop.shp import get_ext as gext

            isrc  = os.path.dirname(ingeo)
            geolyr = os.path.basename(ingeo)

            if isrc[-4:] != '.gdb':
                isrc = os.path.dirname(isrc)
            
            ishp = True
        
        else: return None
    
    ext = gext(isrc, lyrname=None if not ishp else geolyr)

    
    if oepsg:
        from glass.prop.prj import get_epsg
        
        iepsg = get_epsg(isrc, lyrname=geolyr)
        
        if not iepsg:
            raise ValueError('cannot get EPSG of input file')
        
        if iepsg != oepsg:
            from glass.gp.gobj    import new_pnt
            from glass.prj.obj import prj_ogrgeom
            
            bt_left = prj_ogrgeom(new_pnt(
                ext[0], ext[2]), iepsg, oepsg,
                api='ogr' if oepsg != 4326 else 'shapely'
            )
            top_right = prj_ogrgeom(new_pnt(
                ext[1], ext[3]), iepsg, oepsg,
                api='ogr' if oepsg != 4326 else 'shapely'
            )
            
            left , bottom = bt_left.GetX(), bt_left.GetY()
            right, top    = top_right.GetX(), top_right.GetY()
            
            ext = [left, right, bottom, top]
    
    return ext



"""
GeoPandas Related
"""

def featext_to_dfcols(df: gpd.GeoDataFrame, geomCol: str) -> gpd.GeoDataFrame:
    """
    Add the bounding box of each feature as columns.

    Parameters
    ----------
    df : geopandas.GeoDataFrame
        Input data.
    geomCol : str
        Geometry column.

    Returns
    -------
    geopandas.GeoDataFrame
        Copy of ``df`` with columns ``minx``, ``miny``, ``maxx``, ``maxy``.
    """
    
    return df.merge(
        df[geomCol].bounds, how='inner',
        left_index=True, right_index=True
    )


def get_dfext(df: gpd.GeoDataFrame, geomCol: str = 'geometry') -> list[float]:
    """
    Return the extent of a GeoDataFrame.

    Parameters
    ----------
    df : geopandas.GeoDataFrame
        Input data.
    geomCol : str, default 'geometry'
        Geometry column.

    Returns
    -------
    list of float
        ``[left, right, bottom, top]``.
    """

    geomCol = "geometry" if not geomCol else geomCol

    ndf = featext_to_dfcols(df, geomCol)

    return [
        # left, right
        ndf.minx.min(), ndf.maxx.max(),
        # Bottom, top
        ndf.miny.min(), ndf.maxy.max()
    ]

