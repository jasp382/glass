"""
Aggreation tools
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd
    from pandas.core.groupby import DataFrameGroupBy



def df_groupBy(df: pd.DataFrame, grpCols: str | list[str], STAT: str | None = None,
               STAT_FIELD: str | None = None) -> pd.DataFrame | DataFrameGroupBy:
    """
    Group a DataFrame and optionally aggregate one column.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.
    grpCols : str or list of str
        Grouping columns.
    STAT : str, optional
        ``'MIN'``, ``'MAX'`` or ``'SUM'``; without it the groupby object is
        returned.
    STAT_FIELD : str, optional
        Column aggregated with ``STAT`` (required with it).

    Returns
    -------
    pandas.DataFrame or DataFrameGroupBy
        Aggregated table, or the groupby object.

    Raises
    ------
    ValueError
        If ``grpCols`` is empty, ``STAT_FIELD`` is missing or ``STAT`` is not
        valid.
    """
    
    from glass.pys import obj_to_lst
    
    grpCols = obj_to_lst(grpCols)
    
    if not grpCols:
        raise ValueError("grpCols value is not valid")
    
    if not STAT:
        newDf = df.groupby(grpCols, axis=0, as_index=False)
    
    else:
        if not STAT_FIELD:
            raise ValueError("To use STAT, you must specify STAT_FIELD")
        
        if STAT == 'MIN':
            newDf = df.groupby(
                grpCols, axis=0, as_index=False
            )[STAT_FIELD].min()
        
        elif STAT == 'MAX':
            newDf = df.groupby(
                grpCols, axis=0, as_index=False
            )[STAT_FIELD].max()
        
        elif STAT == 'SUM':
            newDf = df.groupby(
                grpCols, axis=0, as_index=False
            )[STAT_FIELD].sum()
        
        else:
            raise ValueError(f"{STAT} is not a valid option")
    
    return newDf

