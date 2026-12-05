"""
Create and convert single geometry objects (OGR, Shapely, GEOS).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.contrib.gis.geos import GEOSGeometry
    from shapely.geometry import Polygon


from osgeo import ogr

from glass.prj.obj import prj_ogrgeom

"""
Create Geometries
"""

def new_pnt(x: float, y: float) -> ogr.Geometry:
    """
    Create an OGR point.

    Parameters
    ----------
    x : float
        X.
    y : float
        Y.

    Returns
    -------
    osgeo.ogr.Geometry
        Point.
    """
    
    pnt = ogr.Geometry(ogr.wkbPoint)
    pnt.AddPoint(float(x), float(y))
    
    return pnt


def create_polygon(points: list, api: str = 'ogr') -> ogr.Geometry | Polygon:
    """
    Create a polygon from a closed sequence of points.

    Parameters
    ----------
    points : list
        (x, y) tuples or OGR points; first and last should be equal.
    api : str, default 'ogr'
        ``'ogr'`` or ``'shapely'``.

    Returns
    -------
    osgeo.ogr.Geometry or shapely.geometry.Polygon
        Polygon.
    """

    if api == 'shapely':
        from shapely.geometry import Polygon

        polygon = Polygon(points)

        return polygon
    
    else:
        ring = ogr.Geometry(ogr.wkbLinearRing)
    
        for pnt in points:
            if type(pnt) == tuple or type(pnt) == list:
                ring.AddPoint(pnt[0], pnt[1])
            else:
                ring.AddPoint(pnt.GetX(), pnt.GetY())
    
        polygon = ogr.Geometry(ogr.wkbPolygon)
        polygon.AddGeometry(ring)
    
    return polygon


def wkt_to_geom(wktTxt: str, withSpecialChar: bool | None = None) -> ogr.Geometry:
    """
    Create an OGR geometry from WKT.

    Parameters
    ----------
    wktTxt : str
        WKT.
    withSpecialChar : bool, optional
        Decode a URL-safe WKT where ``v``, ``e``, ``p``, ``f``, ``u`` stand for
        ``,``, space, ``.``, ``(``, ``)``.

    Returns
    -------
    osgeo.ogr.Geometry
        Geometry.
    """
    
    if withSpecialChar:
        wktTxt = wktTxt.replace('v', ',').replace('e', ' ').replace(
            'p', '.').replace('f', '(').replace('u', ')')
    
    geom = ogr.CreateGeometryFromWkt(wktTxt)
    
    return geom


def polygon_to_multipolygon(wkt: str) -> str | None:
    """
    Convert a WKT polygon to a multipolygon.

    Parameters
    ----------
    wkt : str
        Polygon or multipolygon WKT.

    Returns
    -------
    str or None
        Multipolygon WKT, or None for other geometry types.
    """

    from shapely.wkt import loads
    from shapely.geometry.multipolygon import MultiPolygon

    geom = loads(wkt)

    if geom.geom_type == 'Polygon':
        ngeom = MultiPolygon([geom])
    elif geom.geom_type == 'MultiPolygon':
        ngeom = geom
    else:
        ngeom = None
    
    return ngeom if not ngeom else ngeom.wkt


def gext_to_polygon(igeom: str | ogr.Geometry, outiswkt: bool = True) -> str | ogr.Geometry:
    """
    Bounding-box polygon of a geometry.

    Parameters
    ----------
    igeom : str or osgeo.ogr.Geometry
        Geometry or WKT.
    outiswkt : bool, default True
        Return WKT.

    Returns
    -------
    str or osgeo.ogr.Geometry
        Polygon.
    """

    if type(igeom) == str:
        g = ogr.CreateGeometryFromWkt(igeom)
    
    else:
        g = igeom

    left, right, bottom, top = g.GetEnvelope()

    ext_geom = create_polygon([
        (left, top),
        (right, top),
        (right, bottom),
        (left, bottom),
        (left, top)
    ], api='ogr')

    return ext_geom.ExportToWkt() if outiswkt else ext_geom


def get_centroid(wkt: str, epsg: int | None = None, reprj: int | None = None, rgeos: bool | None = None) -> str | GEOSGeometry | None:
    """
    Centroid of a WKT geometry (2D).

    Parameters
    ----------
    wkt : str
        WKT.
    epsg : int, optional
        EPSG code of the input.
    reprj : int, optional
        Reproject to this EPSG code.
    rgeos : bool, optional
        Return a Django ``GEOSGeometry`` (needs ``epsg``).

    Returns
    -------
    str, GEOSGeometry or None
        Centroid, or None for invalid WKT.

    Raises
    ------
    ValueError
        If ``rgeos`` is set without ``epsg``.
    """

    from django.contrib.gis.geos import GEOSGeometry

    geom = wkt_to_geom(wkt)

    if not geom: return None

    g = geom.Centroid()

    if reprj:
        g = prj_ogrgeom(g, epsg, reprj, api="shply")
    
    g.FlattenTo2D()

    nwkt = g.ExportToWkt()

    if not rgeos: return nwkt

    else:
        if epsg and reprj:
            return GEOSGeometry(nwkt, srid=reprj)
        
        elif epsg and not reprj:
            return GEOSGeometry(nwkt, srid=epsg)
        
        else:
            raise ValueError((
                "To return GEOSGeometry, you need to define "
                "epsg parameter"
            ))


def wkt_sanitize(wkt: str, epsg: int | None = None, reprj: int | None = None, rgeos: bool | None = None) -> str | GEOSGeometry | None:
    """
    Flatten a WKT geometry to 2D (and optionally reproject it) for use in Django
    models.

    Parameters
    ----------
    wkt : str
        WKT.
    epsg : int, optional
        EPSG code of the input.
    reprj : int, optional
        Reproject to this EPSG code.
    rgeos : bool, optional
        Return a Django ``GEOSGeometry`` (needs ``epsg``).

    Returns
    -------
    str, GEOSGeometry or None
        Geometry, or None for invalid WKT.

    Raises
    ------
    ValueError
        If ``rgeos`` is set without ``epsg``.
    """

    from django.contrib.gis.geos import GEOSGeometry

    geom = wkt_to_geom(wkt)

    if not geom: return None

    if reprj:
        geom = prj_ogrgeom(geom, epsg, reprj, api="shply")

    geom.FlattenTo2D()

    nwkt = geom.ExportToWkt()

    if not rgeos:
        return nwkt
    else:
        if epsg and reprj:
            return GEOSGeometry(nwkt, srid=reprj)
        elif epsg and not reprj:
            return GEOSGeometry(nwkt, srid=epsg)
        
        else:
            raise ValueError((
                "To return GEOSGeometry, you need to define "
                "epsg parameter"
            ))

