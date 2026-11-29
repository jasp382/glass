"""
Geometric properties of feature classes.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from osgeo import ogr



"""
Geometric Properties
"""

def get_cntr_bnd(shp: str | ogr.Geometry, isFile: bool | None = None) -> ogr.Geometry:
    """
    Return the centroid of a boundary (a layer with a single feature).

    Parameters
    ----------
    shp : str or osgeo.ogr.Geometry
        Vector file (with ``isFile=True``; first feature is used) or an OGR
        geometry.
    isFile : bool, optional
        If True, ``shp`` is a file path.

    Returns
    -------
    osgeo.ogr.Geometry
        Centroid point.
    """
    
    from osgeo         import ogr
    from glass.prop.df import drv_name
    
    if isFile:
        shp = ogr.GetDriverByName(
            drv_name(shp)).Open(shp, 0)
    
        lyr = shp.GetLayer()
    
        feat = lyr[0]; geom = feat.GetGeometryRef()
    
    else:
        geom = shp
    
    centroid = geom.Centroid()
    
    cnt = ogr.CreateGeometryFromWkt(centroid.ExportToWkt())
    
    if isFile:
        shp.Destroy()
    
    return cnt

