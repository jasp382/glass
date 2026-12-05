"""
Overlay operations with geometry objects
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from osgeo import ogr
    import geopandas as gpd


def point_in_polygon(point: ogr.Geometry, polygon: ogr.Geometry) -> bool:
    """
    Whether a point is inside a polygon.

    Parameters
    ----------
    point : osgeo.ogr.Geometry
        Point.
    polygon : osgeo.ogr.Geometry
        Polygon.

    Returns
    -------
    bool
        True if the point is within the polygon.
    """
    
    return point.Within(polygon)


def count_pnt_inside_poly(pnt: gpd.GeoDataFrame, cpnt: str | None, polys: gpd.GeoDataFrame, pntattr: str | None = None) -> gpd.GeoDataFrame:
    """
    Count the points inside each polygon (or sum a point attribute).

    Parameters
    ----------
    pnt : geopandas.GeoDataFrame
        Points.
    cpnt : str or None
        Output column (``'count_pnt'``).
    polys : geopandas.GeoDataFrame
        Polygons.
    pntattr : str, optional
        Point attribute to sum instead of counting.

    Returns
    -------
    geopandas.GeoDataFrame
        Polygons with the new column.
    """

    from shapely.wkt import loads

    cpnt = 'count_pnt' if not cpnt else cpnt

    def count_pnt_inside_mapunits(row):
        pg = loads(row.geometry.wkt)

        pnts = pnt.copy()

        pnts['tst_geom'] = pnts.geometry.intersects(pg)

        pnts = pnts[pnts.tst_geom == True]

        pnts.reset_index(drop=True, inplace=True)

        row[cpnt] = pnts.shape[0] if not pntattr else pnts[pntattr].sum()

        return row
    
    polys = polys.apply(lambda x: count_pnt_inside_mapunits(x), axis=1)

    return polys


def pnt_inside_poly(pnt: gpd.GeoDataFrame, poly: gpd.GeoDataFrame, pntgeom: str, polygeom: str,
                    poly_cols_mantain: str | list[str] | None = None,
                    only_points_inside: bool = True) -> gpd.GeoDataFrame:
    """
    Relate each point to the polygon that contains it (cross join +
    ``contains``).

    Parameters
    ----------
    pnt : geopandas.GeoDataFrame
        Points.
    poly : geopandas.GeoDataFrame
        Polygons (geometry column must have a different name).
    pntgeom : str
        Point geometry column.
    polygeom : str
        Polygon geometry column.
    poly_cols_mantain : str or list of str, optional
        Polygon columns to add to the points.
    only_points_inside : bool, default True
        Drop points outside every polygon.

    Returns
    -------
    geopandas.GeoDataFrame
        Points with polygon attributes.

    Notes
    -----
    The cross join needs memory proportional to points x polygons.
    """

    from glass.pys import obj_to_lst

    poly_cols_mantain = obj_to_lst(poly_cols_mantain)
    poly_cols_mantain = [] if not poly_cols_mantain else poly_cols_mantain

    # Join the tables
    # each record of pnt table will be
    # related with each record of poly table
    # new table will have a number of records
    # equal to pnt records x poly records
    pnt['aid']  = 1
    poly['bid'] = 1

    pnt = pnt.merge(poly, how='left', left_on='aid', right_on='bid')

    # Check which polygons contain each point
    pnt['iscontain'] = pnt[polygeom].contains(pnt[pntgeom])

    dcols = [c for c in poly.columns.values \
        if c not in poly_cols_mantain] + ['aid']
    
    if only_points_inside:
        # Get final dataframe
        pnt = pnt[pnt.iscontain == True]

        pnt.reset_index(drop=True, inplace=True)

        dcols.append("iscontain")
    
    pnt.drop(dcols, axis=1, inplace=True)

    return pnt

