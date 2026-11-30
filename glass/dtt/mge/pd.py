"""
Support operations with Pandas objects
"""

from __future__ import annotations


import pandas as pd


def merge_df(dfs: list[pd.DataFrame], ignIndex: bool = True, ignoredfstype: bool | None = None) -> pd.DataFrame:
    """
    Concatenate several DataFrames.

    Parameters
    ----------
    dfs : list of pandas.DataFrame
        DataFrames.
    ignIndex : bool, default True
        Reset the index.
    ignoredfstype : bool, optional
        Skip the check that ``dfs`` is a list.

    Returns
    -------
    pandas.DataFrame
        Concatenated data.

    Raises
    ------
    ValueError
        If ``dfs`` is not a list.
    """
    
    if type(dfs) != list and not ignoredfstype:
        raise ValueError('dfs should be a list with Pandas Dataframe')
    
    result = pd.concat(dfs, ignore_index=ignIndex)
    
    return result
