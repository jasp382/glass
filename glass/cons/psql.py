"""
Constants for PostgreSQL Operations
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

    import pandas as pd


PG_SPECIAL_WORDS = [
    'table', 'column', 'natural', 'group', 'left', 'right',
    'order'
]


"""
PostgreSQL Types
"""
def map_psqltypes(oid: int, python: bool = True) -> type | str:
    """
    Map a PostgreSQL type OID (``pg_type.oid``) to a Python type or a type name.

    Parameters
    ----------
    oid : int
        Type OID (``SELECT oid, typname FROM pg_type``).
    python : bool, default True
        If True, return a Python type (``str``, ``int``, ``float``) or
        ``'geometry'``; otherwise a SQL type name.

    Returns
    -------
    type or str
        Mapped type.

    Raises
    ------
    ValueError
        If the OID is unknown and lower than 100000.

    Notes
    -----
    OIDs of extension types (PostGIS, hstore) differ between databases: OIDs of
    100000 or more are assumed to be geometries.
    """
    
    index = 1 if not python else 0
    
    pg_types = {
        18     : [str,        'text'],
        20     : [int,        'integer'],
        21     : [int,        'integer'],
        23     : [int,        'integer'],
        25     : [str,        'text'],
        700    : [float,      'decimal'],
        701    : [float,      'decimal'],
        1043   : [str,        'text'],
        1700   : [float,       'numeric'],
        16400  : ['geometry', 'geometry'],
        18013  : ['geometry', 'geometry'],
        18823  : ['geometry', 'geometry'],
        20155  : [str,        'hstore'],
        24270  : [str,        'hstore'],
        28386  : [str,        'hstore'],
        29254  : [str,        'hstore'],
        38467  : [str,        'hstore'],
        77768  : ['geometry', 'geometry'],
        147348 : ['geometry', 'geometry'],
        157351 : ['geometry', 'geometry'],
        244228 : ['geometry', 'geometry'],
        321695 : ['geometry', 'geometry']
    }
    
    if oid not in pg_types and oid >= 100000:
        return 'geometry'
    
    elif oid not in pg_types and (oid > 20155 and oid < 38467):
        if python:
            return str
        else:
            return 'text'
    
    elif oid not in pg_types and oid < 100000:
        raise ValueError('OID {} not in pg_types'.format(str(oid)))
    
    return pg_types[oid][index]


def pnd_maps_pgtypes(type_: str) -> str:
    """
    Map a pandas dtype name to a PostgreSQL type.

    Parameters
    ----------
    type_ : str
        ``'int32'``, ``'int64'``, ``'float32'``, ``'float64'`` or ``'object'``.

    Returns
    -------
    str
        ``'bigint'``, ``'decimal'`` or ``'text'``.

    Raises
    ------
    KeyError
        For other dtypes.
    """
    __types = {
        'int32'   : 'bigint',
        'int64'   : 'bigint',
        'float32' : 'decimal',
        'float64' : 'decimal',
        'object'  : 'text',
        'str'     : 'text',  # pandas >= 3
        'string'  : 'text'
    }
    
    return __types[type_]

def pgtypes_from_pnddf(df: pd.DataFrame) -> dict[str, str]:
    """
    Return the PostgreSQL type of each column of a DataFrame.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.

    Returns
    -------
    dict of {str: str}
        Column -> PostgreSQL type (see :func:`pnd_maps_pgtypes`).
    """
    
    dataTypes = dict(df.dtypes)
    
    return {col : pnd_maps_pgtypes(
        str(dataTypes[col])) for col in dataTypes}


def con_psql(db_set: str | None = 'default') -> dict[str, Any]:
    """
    Return a PostgreSQL connection profile from ``con-postgresql.json``.

    Parameters
    ----------
    db_set : str, default 'default'
        Profile name; ``'default'`` is used if None or not found.

    Returns
    -------
    dict
        Connection parameters (``HOST``, ``PORT``, ``USER``, ``PASSWORD``,
        ``TEMPLATE``).
    """

    import json, os

    con_param = json.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'con-postgresql.json'
    ), 'r'))

    db_set = 'default' if db_set == None or \
        db_set not in con_param else db_set

    return con_param[db_set]
