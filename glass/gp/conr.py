"""
Geometry conversion/change operations
"""

from __future__ import annotations


def orig_dest_to_polyline(srcPoints: str, srcField: str, destPoints: str, destField: str, outShp: str) -> str:
    """
    Connect each origin point to its destination point with a straight line.

    Parameters
    ----------
    srcPoints : str
        Origin points.
    srcField : str
        Relation column of the origins.
    destPoints : str
        Destination points.
    destField : str
        Relation column of the destinations.
    outShp : str
        Output line file.

    Returns
    -------
    str
        ``outShp``.
    """
    
    from geopandas        import GeoDataFrame
    from shapely.geometry import LineString
    from glass.rd.shp   import shp_to_obj
    from glass.wt.shp   import df_to_shp
    
    srcPnt = shp_to_obj(srcPoints)
    desPnt = shp_to_obj(destPoints)
    
    joinDf = srcPnt.merge(
        desPnt, how='inner',
        left_on=srcField, right_on=destField
    )
    
    joinDf["geometry"] = joinDf.apply(
        lambda x: LineString(
            x["geometry_x"], x["geometry_y"]
        ), axis=1
    )
    
    joinDf.drop(["geometry_x", "geometry_y"], axis=1, inplace=True)
    
    a = GeoDataFrame(joinDf)
    
    df_to_shp(joinDf, outShp)
    
    return outShp

