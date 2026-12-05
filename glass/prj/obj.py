"""
Project Geometries
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from osgeo import ogr

    import geopandas as gpd


def prj_ogrgeom(geom: ogr.Geometry | str, in_epsg: int, out_epsg: int, api: str = 'ogr') -> ogr.Geometry:
    """
    Reproject one geometry.

    Parameters
    ----------
    geom : osgeo.ogr.Geometry or str
        Geometry or WKT.
    in_epsg : int
        Source EPSG code.
    out_epsg : int
        Target EPSG code.
    api : str, default 'ogr'
        ``'ogr'`` or ``'shapely'``/``'shply'`` (pyproj, always x/y order).

    Returns
    -------
    osgeo.ogr.Geometry
        Reprojected geometry.

    Raises
    ------
    ValueError
        If ``api`` is not available.
    """

    from osgeo import ogr
    
    _geom = geom if type(geom) == str else geom.ExportToWkt()

    if api == 'ogr':
        from glass.prop.prj import trans_param

        newg = ogr.CreateGeometryFromWkt(_geom)

        newg.Transform(trans_param(in_epsg, out_epsg))
    
    elif api == 'shapely' or api == 'shply':
        import pyproj
        from shapely.ops import transform
        from shapely.wkt import loads

        shpgeom = loads(_geom)

        srs_in = pyproj.Proj(f'epsg:{str(in_epsg)}')
        srs_ou = pyproj.Proj(f'epsg:{str(out_epsg)}')

        proj = pyproj.Transformer.from_proj(
            srs_in, srs_ou, always_xy=True
        ).transform

        newg = transform(proj, shpgeom)
        newg = ogr.CreateGeometryFromWkt(newg.wkt)
    
    else:
        raise ValueError(f'API {api} is not available')

    return newg


def df_prj(df: gpd.GeoDataFrame, out_epsg: int) -> gpd.GeoDataFrame:
    """
    Reproject a GeoDataFrame.

    Parameters
    ----------
    df : geopandas.GeoDataFrame
        Data.
    out_epsg : int
        Target EPSG code.

    Returns
    -------
    geopandas.GeoDataFrame
        Reprojected copy.
    """

    out_df = df.to_crs(f'EPSG:{str(out_epsg)}')

    return out_df
