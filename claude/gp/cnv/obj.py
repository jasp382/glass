"""
Change Geometry types
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from osgeo import ogr


import geopandas as gp
import pandas as pd

from scipy.spatial import ConvexHull
from shapely       import geometry


def multipart_to_single(df: gp.GeoDataFrame, geomType: str, use_explode: bool = True) -> gp.GeoDataFrame:
    """
    Split multipart geometries into single parts.

    Parameters
    ----------
    df : geopandas.GeoDataFrame
        Data.
    geomType : str
        Single geometry type (``'Polygon'``, ``'LineString'``...), used when
        ``use_explode`` is False.
    use_explode : bool, default True
        Use ``GeoDataFrame.explode``.

    Returns
    -------
    geopandas.GeoDataFrame
        Single-part data.
    """

    if not use_explode:
        df_wsingle = df[df.geometry.type == geomType]
        df_wmulti  = df[df.geometry.type == 'Multi' + geomType]
    
        for i, row in df_wmulti.iterrows():
            series_geom = pd.Series(row.geometry)
        
            ndf = pd.concat([pd.DataFrame(row).T]*len(series_geom))
        
            ndf['geometry'] = series_geom
        
            df_wsingle = pd.concat([df_wsingle, ndf])
    
        df_wsingle.reset_index(inplace=True, drop=True)
        df_wsingle = gp.GeoDataFrame(
            df_wsingle, crs=df.crs, geometry=df_wsingle.geometry
        )
    
        return df_wsingle
    
    ndf = df.explode(index_parts=False)

    return ndf


def single_to_multipart(singlegeom: list, iswkt: bool | None = None, out_wkt: bool | None = None) -> ogr.Geometry | str:
    """
    Combine single geometries (points, lines or polygons) into one multi-
    geometry.

    Parameters
    ----------
    singlegeom : list
        OGR geometries or WKT strings, all of the same type.
    iswkt : bool, optional
        The items are WKT.
    out_wkt : bool, optional
        Return WKT.

    Returns
    -------
    osgeo.ogr.Geometry or str
        Multi-geometry.
    """

    from osgeo import ogr

    ref_g = singlegeom[0] if not iswkt else \
        ogr.CreateGeometryFromWkt(singlegeom[0])

    gtype = ref_g.GetGeometryName()

    if gtype == 'POINT':
        ngeom = ogr.Geometry(ogr.wkbMultiPoint)
    
    elif gtype == 'LINESTRING':
        ngeom = ogr.Geometry(ogr.wkbMultiLineString)
    
    elif gtype == 'POLYGON':
        ngeom = ogr.Geometry(ogr.wkbMultiPolygon)
    
    for g in singlegeom:
        p = ogr.CreateGeometryFromWkt(g) if iswkt else g

        ngeom.AddGeometry(p)
    
    return ngeom if not out_wkt else ngeom.ExportToWkt()



def dfpnt_to_convex_hull(pntDf: pd.DataFrame, xCol: str, yCol: str, epsg: int, outEpsg: int | None = None,
                         outShp: str | None = None) -> gp.GeoDataFrame | str:
    """
    Convex hull polygon of points stored as X and Y columns.

    Parameters
    ----------
    pntDf : pandas.DataFrame
        Points.
    xCol : str
        X column.
    yCol : str
        Y column.
    epsg : int
        EPSG code.
    outEpsg : int, optional
        Reproject the result.
    outShp : str, optional
        Write the result to this file.

    Returns
    -------
    geopandas.GeoDataFrame or str
        The hull, or ``outShp``.
    """
    
    
    hull = ConvexHull(pntDf[[xCol, yCol]])
    
    poly = geometry.Polygon([[
        pntDf[xCol].iloc[idx], pntDf[yCol].iloc[idx]
    ] for idx in hull.vertices])
    
    convexDf = gp.GeoDataFrame(
        [1], columns=['cat'],
        crs='EPSG:' + str(epsg), geometry=[poly]
    )
    
    if outEpsg and outEpsg != epsg:
        from glass.prj.obj import df_prj
        
        convexDf = df_prj(convexDf, outEpsg)
    
    if outShp:
        from glass.wt.shp import df_to_shp
        
        return df_to_shp(convexDf, outShp)
    
    return convexDf


def geodf_to_cnvhull(gdf: gp.GeoDataFrame, attr: str, geom: str) -> gp.GeoDataFrame:
    """
    Convex hull of the points of each group.

    Parameters
    ----------
    gdf : geopandas.GeoDataFrame
        Points.
    attr : str
        Group column.
    geom : str
        Geometry column.

    Returns
    -------
    geopandas.GeoDataFrame
        One hull per group.
    """

    from glass.prop.prj   import df_epsg
    from glass.dtt.mge.pd import merge_df

    epsg = df_epsg(gdf, geom)

    attr_val = gdf[attr].unique()

    ngdf = []
    for v in attr_val:
        _gdf = gdf[gdf[attr] == v]

        _gdf["geom_x"] = gdf[geom].x
        _gdf["geom_y"] = gdf[geom].y

        hull = ConvexHull(_gdf[["geom_x", "geom_y"]])

        poly = geometry.Polygon([[
            _gdf.geom_x.iloc[idx], _gdf.geom_y.iloc[idx]
        ] for idx in hull.vertices])

        cdf = gp.GeoDataFrame(
            [v], columns=[attr],
            crs=f"EPSG:{epsg}", geometry=[poly]
        )

        ngdf.append(cdf)
    
    odf = merge_df(ngdf)

    return odf



def centroid_dfgeoms(df: gp.GeoDataFrame, geom: str, epsg: int | None = None) -> gp.GeoDataFrame:
    """
    Replace geometries by their centroids.

    Parameters
    ----------
    df : geopandas.GeoDataFrame
        Data (not changed).
    geom : str
        Geometry column.
    epsg : int, optional
        Set this CRS on the result.

    Returns
    -------
    geopandas.GeoDataFrame
        Copy with centroids.
    """

    _df = df.copy(deep=True)

    _df[geom] = gp.GeoSeries(_df[geom].centroid)

    if epsg:
        _df = gp.GeoDataFrame(_df, geometry=geom, crs=f"EPSG:{str(epsg)}")
    
    return _df

