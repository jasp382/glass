"""
Write DataFrames to relational databases.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


from glass.sql.c import alchemy_engine


def df_to_db(db: str, df: pd.DataFrame, table: str, append: bool | None = None,
             api: str = 'psql', epsg: int | None = None, geom_type: str | None = None,
             col_geom: str | None = None, dbset: str = 'default') -> str:
    """
    Write a DataFrame or GeoDataFrame to a PostgreSQL/PostGIS or SQLite table.

    Geometries are converted to multi-part and written with
    ``geoalchemy2.Geometry``.

    Parameters
    ----------
    db : str
        Database name (PostgreSQL) or file (SQLite).
    df : pandas.DataFrame
        Data to write.
    table : str
        Destination table.
    append : bool, optional
        If True, append to an existing table; otherwise the table is replaced.
    api : str, default 'psql'
        ``'psql'`` or ``'sqlite'``.
    epsg : int, optional
        EPSG code of the geometries; read from ``df`` if omitted.
    geom_type : str, optional
        Geometry type (e.g. ``'MultiPolygon'``); detected if omitted.
    col_geom : str, optional
        Geometry column. If omitted, ``df`` is written as a plain table.
    dbset : str, default 'default'
        Connection profile in ``glass/cons/con-postgresql.json``.

    Returns
    -------
    str
        ``table``.

    Raises
    ------
    ValueError
        If ``api`` is not supported.
    """

    from geoalchemy2 import Geometry, WKTElement

    from glass.prop.shp import get_gtype
    from glass.pd.geom  import force_multipart
    from glass.prop.prj import df_epsg
    
    if api != 'psql' and api != 'sqlite':
        raise ValueError(f'API {api} is not available')
    
    if col_geom:
        epsg = df_epsg(df, col_geom) if not epsg else epsg
    
        # For geometry if necessary
        gtype = get_gtype(
            df, name=True, geomCol=col_geom,
            py_cls=False, gisApi='pandas'
        ) if not geom_type else geom_type

        df = force_multipart(df, col_geom, epsg, gtype=gtype)

    
    pgengine = alchemy_engine(db, api=api, dbset=dbset)

    newdf = df.copy()
    
    if col_geom:
        newdf[col_geom] = newdf[col_geom].apply(
            lambda x : WKTElement(x.wkt, srid=epsg)
        )
        
        newdf.to_sql(
            table, pgengine,
            if_exists='replace' if not append else 'append',
            index=False, dtype={col_geom : Geometry(gtype.upper(), srid=epsg)}
        )
    
    else:
        newdf.to_sql(
            table, pgengine,
            if_exists='replace' if not append else 'append',
            index=False
        )
    
    return table

