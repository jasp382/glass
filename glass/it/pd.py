"""
Convert DataFrames, dicts and GeoJSON objects to GeoDataFrames.
"""

from __future__ import annotations

import pandas as pd
from geopandas import GeoDataFrame

def pnt_dfwxy_to_geodf(df: pd.DataFrame, colX: str, colY: str, epsg: int) -> GeoDataFrame:
    """
    Create a point GeoDataFrame from a DataFrame with X and Y columns.

    Parameters
    ----------
    df : pandas.DataFrame
        Data with numeric coordinate columns.
    colX : str
        X column (removed from the output).
    colY : str
        Y column (removed from the output).
    epsg : int
        EPSG code of the coordinates.

    Returns
    -------
    geopandas.GeoDataFrame
        Points in a ``geometry`` column.
    """
    
    from shapely.geometry import Point
    
    geoms = [Point(xy) for xy in zip(df[colX], df[colY])]
    
    gdata = GeoDataFrame(
        df, crs=f'EPSG:{str(epsg)}',
        geometry=geoms
    )

    gdata.drop([colX, colY], axis=1, inplace=True)
    
    return gdata


def df_to_geodf(df: pd.DataFrame, colGeom: str, epsg: int, cols: list[str] | None = None) -> GeoDataFrame:
    """
    Create a GeoDataFrame from a DataFrame with a Shapely geometry column.

    Parameters
    ----------
    df : pandas.DataFrame
        Data (a dict or list of records is also accepted).
    colGeom : str
        Geometry column.
    epsg : int
        EPSG code.
    cols : list of str, optional
        Columns to keep.

    Returns
    -------
    geopandas.GeoDataFrame
        Data with geometries.
    """
    
    return GeoDataFrame(
        df, columns=cols,
        crs=f'EPSG:{epsg}', geometry=colGeom
    )


def obj_to_geodf(obj: dict | list, geom: str, epsg: int, cols: list[str] | None = None) -> GeoDataFrame:
    """
    Create a GeoDataFrame from a dict or list of records with WKT geometries.

    Parameters
    ----------
    obj : dict or list
        Data accepted by ``pandas.DataFrame``.
    geom : str
        Column/key with WKT strings.
    epsg : int
        EPSG code.
    cols : list of str, optional
        Columns to keep.

    Returns
    -------
    geopandas.GeoDataFrame
        Data with Shapely geometries.
    """

    from shapely import wkt

    df = pd.DataFrame(obj, columns=cols)

    df[geom] = df[geom].apply(wkt.loads)

    return df_to_geodf(df, geom, epsg, cols=None)


def json_obj_to_geodf(json_obj: dict, epsg: int) -> GeoDataFrame:
    """
    Create a GeoDataFrame from a GeoJSON ``FeatureCollection`` dict.

    Parameters
    ----------
    json_obj : dict
        GeoJSON object with a ``features`` list.
    epsg : int
        EPSG code.

    Returns
    -------
    geopandas.GeoDataFrame
        One row per feature.
    """
    
    return GeoDataFrame.from_features(
        json_obj['features'], f'EPSG:{str(epsg)}'
    )
