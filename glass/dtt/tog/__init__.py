"""
Data to Geometry
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from osgeo import ogr




def shpext_to_boundary(in_shp: str, out_srs: int | None = None) -> ogr.Geometry:
    """
    Polygon with the extent of a vector file.

    Parameters
    ----------
    in_shp : str
        Vector file.
    out_srs : int, optional
        Reproject the polygon to this EPSG code.

    Returns
    -------
    osgeo.ogr.Geometry
        Extent polygon.
    """

    from glass.prop.ext import get_ext
    from glass.gp.gobj     import create_polygon

    # Get Extent
    ext = get_ext(in_shp)

    # Create points of the new boundary based on the extent
    boundary_points = [
        (ext[0], ext[3]), (ext[1], ext[3]),
        (ext[1], ext[2]), (ext[0], ext[2]), (ext[0], ext[3])
    ]
    polygon = create_polygon(boundary_points)

    if out_srs:
        from glass.prop.prj import shp_epsg

        in_srs = shp_epsg(in_shp)

        if in_srs != out_srs:
            from glass.prj.obj import prj_ogrgeom

            poly = prj_ogrgeom(polygon, in_srs, out_srs,
                api='shply')

            return poly
        
        else:
            return polygon
    else:
        return polygon

