"""
GeoDataFrame properties.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd


def geom_type(df: gpd.GeoDataFrame, gcol: str = 'geometry') -> str | None:
    """
    Return the geometry type of a GeoDataFrame.

    When single and multi-part types are mixed, the multi-part type is returned
    (e.g. ``'MultiPolygon'`` for Polygon + MultiPolygon).

    Parameters
    ----------
    df : geopandas.GeoDataFrame
        Input data.
    gcol : str, default 'geometry'
        Geometry column.

    Returns
    -------
    str or None
        Geometry type name; None if several types exist and none is multi-part.

    Raises
    ------
    ValueError
        If ``df`` has no geometries.
    """

    g = df[gcol].geom_type.unique()

    if len(g) == 1:
        return g[0]
        
    elif len(g) == 0:
        raise ValueError(
            "It was not possible to identify geometry type"
        )
        
    else:
        for i in g:
            if i.startswith('Multi'):
                return i

