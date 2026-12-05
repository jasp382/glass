"""
Split Pandas DataFrame
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd



def df_split(df: pd.DataFrame, ndf: int, nrows: bool | None = None, resetidx: bool = True) -> list[pd.DataFrame]:
    """
    Split a DataFrame into several.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.
    ndf : int
        Number of parts, or rows per part with ``nrows``.
    nrows : bool, optional
        If True, ``ndf`` is the number of rows of each part.
    resetidx : bool, default True
        Reset the index of each part.

    Returns
    -------
    list of pandas.DataFrame
        Parts.
    """

    import numpy as npdf

    if nrows:
        __ndf = df.shape[0] / ndf
        ndf = __ndf if int(__ndf) == __ndf else int(__ndf) + 1

    dfs = npdf.array_split(df, ndf)

    if resetidx:
        for i in range(len(dfs)):
            dfs[i].reset_index(inplace=True, drop=True)

    return dfs


def df_split_by_attrval(df: pd.DataFrame, attr: str) -> list[pd.DataFrame]:
    """
    Split a DataFrame by the values of a column.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.
    attr : str
        Column.

    Returns
    -------
    list of pandas.DataFrame
        One part per distinct value.
    """

    values = df[attr].unique()

    new_dfs = []
    for v in values:
        new_df = df[df[attr] == v]

        new_dfs.append(new_df)
    
    return new_dfs

