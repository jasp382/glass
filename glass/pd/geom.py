"""
Do things with GeoPandas Geometries
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd


#import geopandas as gp
from geoalchemy2 import WKTElement
from shapely.geometry.multipoint import MultiPoint
from shapely.geometry.multilinestring import MultiLineString
from shapely.geometry.multipolygon import MultiPolygon


def force_multipart(df: gpd.GeoDataFrame, geomcol: str, epsg: int, gtype: str | None = None,
                    r_wkt: bool = True) -> gpd.GeoDataFrame:
    """
    Convert the geometries of a GeoDataFrame to their multi-part type (used
    before writing to PostGIS).

    Parameters
    ----------
    df : geopandas.GeoDataFrame
        Data (changed in place).
    geomcol : str
        Geometry column.
    epsg : int
        SRID used in the WKT elements.
    gtype : str, optional
        Geometry type of the layer; detected if omitted. Nothing is changed
        unless it is multi-part.
    r_wkt : bool, default True
        If True, return ``geoalchemy2.WKTElement`` objects; otherwise Shapely
        geometries.

    Returns
    -------
    geopandas.GeoDataFrame
        ``df``.
    """

    from glass.prop.shp import get_gtype

    def sanitize_geom(geom, GeomClass, epsg):
        if geom.geom_type.startswith('Multi') and r_wkt:
            return WKTElement(geom.wkt, srid=epsg)
            
        elif geom.geom_type.startswith('Multi') and not r_wkt:
            return geom
        
        elif not geom.geom_type.startswith('Multi') and not r_wkt:
            return GeomClass([geom])
        
        else:
            return WKTElement(GeomClass([geom]).wkt, srid=epsg)
        
    geom_type = get_gtype(
        df, name=True, py_cls=False, gisApi='pandas'
    ) if not gtype else gtype

    if geom_type.startswith('Multi'):
        MultiClass = MultiPolygon if geom_type == 'MultiPolygon' else \
            MultiLineString if geom_type == 'MultiLineString' else MultiPoint
        
        df[geomcol] = df[geomcol].apply(lambda x: sanitize_geom(x, MultiClass, epsg))
    
    #df = gp.GeoDataFrame(df, geometry=geomcol, crs=epsg)
    
    return df
