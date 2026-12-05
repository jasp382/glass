"""
SQLITE Column Types
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


def pnd_map_sqtypes(type_: str) -> str:
    """
    Map a pandas dtype name to a SQLite type.

    Parameters
    ----------
    type_ : str
        ``'int32'``, ``'int64'``, ``'float32'``, ``'float64'`` or ``'object'``.

    Returns
    -------
    str
        ``'integer'``, ``'numeric'`` or ``'text'``.

    Raises
    ------
    KeyError
        For other dtypes.
    """
    __types = {
        'int32'   : 'integer',
        'int64'   : 'integer',
        'float32' : 'numeric',
        'float64' : 'numeric',
        'object'  : 'text',
        'str'     : 'text',  # pandas >= 3
        'string'  : 'text'
    }
    
    return __types[type_]


def sqtypes_from_df(df: pd.DataFrame) -> dict[str, str]:
    """
    Return the SQLite type of each column of a DataFrame.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.

    Returns
    -------
    dict of {str: str}
        Column -> SQLite type.
    """
    
    dataTypes = dict(df.dtypes)
    
    return {col : pnd_map_sqtypes(type_)(
        str(dataTypes[col])) for col in dataTypes}