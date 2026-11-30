"""
Statistic in Dataframes
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


def df_to_freqdf(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """
    Return the frequency table of a column.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.
    col : str
        Column.

    Returns
    -------
    pandas.DataFrame
        Columns ``col``, ``count`` and ``percentage``.
    """
    
    import pandas
    
    freq = df[col].value_counts()
    
    freq = pandas.DataFrame(freq)
    freq.reset_index(inplace=True)
    #freq.rename(columns={col : 'count', 'index' : col}, inplace=True)
    
    Total = freq['count'].sum()
    freq['percentage'] = freq['count'] / Total * 100 
    
    return freq


def get_intervals(df: pd.DataFrame, col: str, nint: int, method: str = 'EQUAL_INTERVALS') -> list[float]:
    """
    Compute class breaks for a numeric column.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.
    col : str
        Column.
    nint : int
        Number of classes.
    method : str, default 'EQUAL_INTERVALS'
        ``'EQUAL_INTERVALS'`` or ``'QUANTILE'``.

    Returns
    -------
    list of float
        ``nint - 1`` inner breaks, rounded to 3 decimals.
    """
    
    method = 'EQUAL_INTERVALS' if not method else method
    
    if method == 'EQUAL_INTERVALS':
        min_val = df[col].min()
        max_val = df[col].max()
        
        amp_int = (max_val - min_val) / nint
        intervals = []
        for i in range(nint-1):
            if not i:
                intervals.append(round(min_val + amp_int, 3))
            else:
                intervals.append(round(intervals[i-1] + amp_int, 3))
    
    elif method == 'QUANTILE':
        Q = []
        S = 0
        
        for i in range(nint - 1):
            S += 1/nint
            Q.append(S)
        
        intervals = [round(
            i, 3
        ) for i in df[col].quantile(Q, interpolation="linear")]
    
    return intervals

