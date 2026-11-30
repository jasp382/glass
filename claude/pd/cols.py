"""
Columns Operations inside Pandas Dataframes
"""

from __future__ import annotations

import pandas as pd

def fld_types(df: pd.DataFrame) -> dict[str, str]:
    """
    Return the dtype name of each column.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.

    Returns
    -------
    dict of {str: str}
        Column -> dtype name.
    """
    
    t = dict(df.dtypes)
    
    return {c : str(t[c]) for c in t}


def col_distinct(df: pd.DataFrame, col: str) -> list:
    """
    List the distinct values of a column.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.
    col : str
        Column.

    Returns
    -------
    list
        Distinct values, in order of appearance.
    """
    
    return list(df[col].unique())


def del_cols_notin_ref(df: pd.DataFrame, flds: str | list[str] | None, geomCol: str | None = None) -> pd.DataFrame:
    """
    Drop every column except the given ones and the geometry column (in place).

    Parameters
    ----------
    df : pandas.DataFrame
        Data (changed in place).
    flds : str or list of str or None
        Columns to keep.
    geomCol : str, optional
        Geometry column; ``'geometry'`` or ``'geom'`` is detected if omitted.

    Returns
    -------
    pandas.DataFrame
        ``df``.
    """
    
    from glass.pys import obj_to_lst
    
    cols  = df.columns.values
    
    F_GEOM = None
    if not geomCol:
        for c in cols:
            if c == 'geometry' or c == 'geom':
                F_GEOM = c
                break
    else:
        F_GEOM = geomCol
        
    if not flds and not F_GEOM:
        return df
    
    elif not flds and F_GEOM:
        Icols = [F_GEOM]
        
    elif flds and F_GEOM:
        Icols = obj_to_lst(flds) + [F_GEOM]
    
    else:
        Icols = obj_to_lst(flds)
    
    DEL_COLS = [c for c in cols if c not in Icols]
    
    df.drop(DEL_COLS, axis=1, inplace=True)
    
    return df


def distinct_of_distinct(df: pd.DataFrame, colMain: str, colTwo: str) -> dict:
    """
    For each distinct value of a column, list the distinct values of another
    column.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.
    colMain : str
        First column.
    colTwo : str
        Second column.

    Returns
    -------
    dict
        ``{value_of_colMain: [values_of_colTwo]}``.
    """
    
    keys = col_distinct(df, colMain)
    
    d = {}
    for k in keys:
        __df = df[df[colMain] == k]
        
        val = col_distinct(__df, colTwo)
        
        d[k] = val
    
    return d


def listval_to_newcols(df: pd.DataFrame, listColumn: str) -> pd.DataFrame:
    """
    Expand a column of lists into one column per position.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.
    listColumn : str
        Column with lists (removed in the output).

    Returns
    -------
    pandas.DataFrame
        New DataFrame with columns ``0``, ``1``, ...
    """
    
    import pandas
    
    newDf = pandas.concat([
        df.drop([listColumn], axis=1),
        df[listColumn].apply(pandas.Series)
    ], axis=1)
    
    return newDf


def splitcol_to_newcols(df: pd.DataFrame, col: str, sep: str, newCols: dict) -> pd.DataFrame:
    """
    Split a text column into several columns.

    Parameters
    ----------
    df : pandas.DataFrame
        Data (a temporary ``lst`` column is added).
    col : str
        Text column.
    sep : str
        Separator.
    newCols : dict
        Names of the new columns: ``{0: name, 1: name, ...}``.

    Returns
    -------
    pandas.DataFrame
        New DataFrame.
    """
    
    df["lst"] = df[col].str.split(sep)
    
    newDf = listval_to_newcols(df, "lst")
    
    newDf.rename(columns=newCols, inplace=True)
    
    return newDf


def dictval_to_cols(df: pd.DataFrame, dictcol: str) -> pd.DataFrame:
    """
    Expand a column of dicts into one column per key.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.
    dictcol : str
        Column with dicts (kept).

    Returns
    -------
    pandas.DataFrame
        New DataFrame; missing keys are NaN.

    Examples
    --------
    Input::

           A                 B
        0  {'a': 3}          6
        1  {'b': 4, 'c': 5}  7

    Output::

           A                 B   a    b    c
        0  {'a': 3}          6   3.0  NaN  NaN
        1  {'b': 4, 'c': 5}  7   NaN  4.0  5.0
    """

    ndf = pd.concat([
        df, df[dictcol].apply(pd.Series)
    ], axis=1)

    return ndf

