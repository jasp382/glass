"""
Conversions between pandas objects and Python containers.
"""

from __future__ import annotations

import pandas as pd

def df_to_dict(df: pd.DataFrame, colsIsIndex: bool | None = None, valueIsList: bool | None = None) -> dict:
    """
    Convert a DataFrame into a dict.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.
    colsIsIndex : bool, optional
        If True, return ``{column: [values]}``.
    valueIsList : bool, optional
        If True (and ``colsIsIndex`` False), return ``{index: [row values]}``.

    Returns
    -------
    dict
        By default ``{index: {column: value}}``.
    """
    
    if not colsIsIndex:
        if not valueIsList:
            return df.to_dict(orient="index")
        else:
            return df.T.to_dict(orient="list")
    
    else:
        return df.to_dict(orient="list")


def df_to_list(df: pd.DataFrame) -> list[dict]:
    """
    Convert a DataFrame into a list of records.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.

    Returns
    -------
    list of dict
        One dict per row.
    """
    
    return df.to_dict(orient="records")


def series_to_list(pndS: pd.Series) -> list:
    """
    Convert a Series into a list.

    Parameters
    ----------
    pndS : pandas.Series
        Data.

    Returns
    -------
    list
        Values.
    """
    
    return pndS.tolist()


def dict_to_df(df: dict) -> pd.DataFrame:
    """
    Create a DataFrame from a dict of rows.

    Parameters
    ----------
    df : dict
        ``{index: {column: value}}``.

    Returns
    -------
    pandas.DataFrame
        One row per key.
    """
    
    import pandas
    
    return pandas.DataFrame.from_dict(df, orient="index")

