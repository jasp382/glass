"""
Run Queries
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd
    import pandas as pd



def q_to_obj(dbname: str, query: str, db_api: str = 'psql', geomCol: str | None = None,
             epsg: int | None = None, of: str = 'df', cols: str | list[str] | None = None,
             dbset: str = 'default') -> pd.DataFrame | gpd.GeoDataFrame | list[dict]:
    """
    Run a query (or read a table) into a DataFrame, GeoDataFrame or list of
    records.

    Parameters
    ----------
    dbname : str
        Database name or SQLite file.
    query : str
        ``SELECT`` query, or a table name.
    db_api : str, default 'psql'
        ``'psql'``, ``'sqlite'`` or ``'mysql'``.
    geomCol : str, optional
        Geometry column; returns a GeoDataFrame (``'psql'`` only).
    epsg : int, optional
        EPSG code of the geometries.
    of : str, default 'df'
        ``'df'`` or ``'dict'`` (list of records).
    cols : str or list of str, optional
        Columns to read when ``query`` is a table name.
    dbset : str, default 'default'
        PostgreSQL connection profile.

    Returns
    -------
    pandas.DataFrame, geopandas.GeoDataFrame or list of dict
        Result.

    Raises
    ------
    ValueError
        If ``geomCol`` is used with another API.
    """

    import pandas as pd
    import geopandas as gp

    from glass.sql.c import alchemy_engine

    pgengine = alchemy_engine(dbname, api=db_api, dbset=dbset)

    if not query.startswith('SELECT '):
        # Assuming query is a table name
        from glass.pys      import obj_to_lst
        from glass.prop.sql import cols_name

        cols = cols_name(dbname, query) if not cols else \
            obj_to_lst(cols)
        
        qcols = ", ".join([f"{query}.{i} AS {i}" for i in cols])

        query = f"SELECT {qcols} FROM {query}"
    
    if not geomCol:
        df = pd.read_sql(query, pgengine, columns=None)
    
    else:
        if db_api == 'psql':
        
            df = gp.GeoDataFrame.from_postgis(
                query, pgengine, geom_col=geomCol,
                crs=f"EPSG:{str(epsg)}" if epsg else None
            )
        
        else:
            raise ValueError('Exporting geometries only works for psql API')
    
    if of == 'dict':
        df = df.to_dict(orient="records")
    
    return df


###############################################################################
###############################################################################


def q_to_ntbl(db: str, outbl: str, query: str, ntblIsView: bool | None = None, api: str = 'psql',
              db__set: str = 'default') -> str:
    """
    Store the result of a query as a new table or view.

    Parameters
    ----------
    db : str
        Database name or SQLite file.
    outbl : str
        New table.
    query : str
        ``SELECT`` query.
    ntblIsView : bool, optional
        ``'psql'`` only: create a view.
    api : str, default 'psql'
        ``'psql'`` or ``'ogr2ogr'`` (SQLite/SpatiaLite through ogr2ogr).
    db__set : str, default 'default'
        PostgreSQL connection profile.

    Returns
    -------
    str
        ``outbl``.

    Raises
    ------
    ValueError
        If ``api`` is not available.
    """
    
    if api == 'psql':
        from glass.sql.c import sqlcon
    
        con = sqlcon(db, dbset=db__set)
    
        curs = con.cursor()

        t = "TABLE" if not ntblIsView else "VIEW"
    
        _q = f"CREATE {t} {outbl} AS {query}"

        curs.execute(_q)
    
        con.commit()
        curs.close()
        con.close()
    
    elif api == 'ogr2ogr':
        """
        Execute a SQL Query in a SQLITE Database and store the result in the
        same database. Uses OGR2OGR instead of the regular SQLITE API
        """
        
        from glass.pys import execmd
        
        cmd = (
            f'ogr2ogr -update -append -f "SQLite" {db} -nln "{outbl}" '
            f'-dialect sqlite -sql "{query}" {db}' 
        )
        
        outcmd = execmd(cmd)
    
    else:
        raise ValueError(f'API {api} is not available!')
    
    return outbl

###############################################################################
###############################################################################


def exec_write_q(db_name: str, queries: str | list[str], api: str = 'psql', dbset: str = 'default') -> None:
    """
    Run queries that change the database (``INSERT``, ``UPDATE``, ``CREATE``,
    ...), committing at the end.

    Parameters
    ----------
    db_name : str
        Database name or SQLite file.
    queries : str or list of str
        Queries, run in order.
    api : str, default 'psql'
        ``'psql'`` or ``'sqlite'``.
    dbset : str, default 'default'
        PostgreSQL connection profile.

    Raises
    ------
    ValueError
        If ``queries`` is empty or ``api`` is not available.
    """
    
    from glass.pys  import obj_to_lst
    
    qs = obj_to_lst(queries)
    
    if not qs:
        raise ValueError("queries value is not valid")
    
    if api == 'psql':
        from glass.sql.c import sqlcon
        
        con = sqlcon(db_name, dbset=dbset)
    
        cs = con.cursor()
    
        for q in qs:
            cs.execute(q)
    
        con.commit()
        cs.close()
        con.close()
    
    elif api == 'sqlite':
        import sqlite3
        
        con = sqlite3.connect(db_name)
        cs  = con.cursor()
        
        for q in qs:
            cs.execute(q)
        
        con.commit()
        cs.close()
        con.close()
    
    else:
        raise ValueError(f'API {api} is not available')
