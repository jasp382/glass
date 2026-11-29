"""
Write GeoDataFrames and Python objects to vector files.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd
    import pandas as pd


import os

def df_to_shp(indf: gpd.GeoDataFrame, outShp: str, layername: str | None = None) -> str:
    """
    Write a GeoDataFrame to a vector file (driver from the extension).

    Parameters
    ----------
    indf : geopandas.GeoDataFrame
        Data to write.
    outShp : str
        Output file.
    layername : str, optional
        GeoPackage only: layer name. If the file exists, the layer is added to
        it.

    Returns
    -------
    str
        ``outShp``.
    """

    from glass.prop.df import drv_name

    drv = drv_name(outShp)

    if drv == 'GPKG' and layername:
        _mode = 'a' if os.path.exists(outShp) else 'w'
        indf.to_file(outShp, driver=drv, layer=layername, mode=_mode)
    
    else:
        indf.to_file(outShp)
    
    return outShp


def obj_to_shp(dd: pd.DataFrame | dict | list, geomkey: str, srs: int, outshp: str,
               lyrname: str | None = None, iswkt: bool | None = None,
               cols: list[str] | None = None) -> str:
    """
    Write a DataFrame or dict with geometries to a vector file.

    Parameters
    ----------
    dd : pandas.DataFrame, dict or list
        Data with a geometry column/key.
    geomkey : str
        Name of the geometry column/key.
    srs : int
        EPSG code.
    outshp : str
        Output file.
    lyrname : str, optional
        GeoPackage layer name.
    iswkt : bool, optional
        If True, geometries are WKT strings (``dd`` converted with
        :func:`glass.it.pd.obj_to_geodf`); otherwise Shapely geometries
        (:func:`glass.it.pd.df_to_geodf`).
    cols : list of str, optional
        Columns to keep.

    Returns
    -------
    str
        ``outshp``.
    """

    if not iswkt:
        from glass.it.pd import df_to_geodf as obj_to_geodf
    
    else:
        from glass.it.pd import obj_to_geodf

        if cols and geomkey not in cols:
            cols.append(geomkey)
    
    geodf = obj_to_geodf(dd, geomkey, srs, cols=cols)
    
    return df_to_shp(geodf, outshp, layername=lyrname)


