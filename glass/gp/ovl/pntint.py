"""
Point Intersection
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


"""
Intersections based on direction
"""

def direct_intersection(PA: tuple[float, float], PB: tuple[float, float], D_AX: float, D_BX: float) -> tuple[float, float]:
    """
    Forward (direct) intersection: coordinates of a point Q from two known
    points and the bearings to Q (surveying).

    Parameters
    ----------
    PA : tuple of float
        (M, P) of point A.
    PB : tuple of float
        (M, P) of point B.
    D_AX : float
        Bearing from A to Q, in degrees.
    D_BX : float
        Bearing from B to Q, in degrees.

    Returns
    -------
    tuple of float
        (M, P) of Q.
    """
    
    import math as mt
    
    PA_X, PA_Y = PA; PB_X, PB_Y = PB
    
    PQ_NUM = (PB_X - PA_X) - (PB_Y - PA_Y) * mt.tan(mt.radians(D_BX))
    
    PQ_DEN = mt.tan(mt.radians(D_AX)) - mt.tan(mt.radians(D_BX))
    
    PQ = (PQ_NUM / PQ_DEN) + PA_X
    
    MQ = ((PQ - PA_Y) * mt.tan(mt.radians(D_AX))) + PA_X
    
    return MQ, PQ


def lateral_intersection(PA: tuple[float, float], PB: tuple[float, float], D_AX: float, D_BX: float) -> tuple[float, float]:
    """
    Lateral intersection: coordinates of a point Q from two known points and the
    bearings to Q (surveying).

    Parameters
    ----------
    PA : tuple of float
        (M, P) of point A.
    PB : tuple of float
        (M, P) of point B.
    D_AX : float
        Bearing from A to Q, in degrees.
    D_BX : float
        Bearing from B to Q, in degrees.

    Returns
    -------
    tuple of float
        (M, P) of Q.
    """
    
    import math as mt
    
    PA_X, PA_Y = PA; PB_X, PB_Y = PB
    
    MQ_NUM = (PB_Y - PA_Y) - (PB_X - PA_X) * (
        mt.cos(mt.radians(D_BX)) / mt.sin(mt.radians(D_BX)))
    
    MQ_DEN = (mt.cos(mt.radians(D_AX)) / mt.sin(mt.radians(D_AX))) - (
        mt.cos(mt.radians(D_AX)) / mt.sin(mt.radians(D_BX)))
    
    MQ = (MQ_NUM / MQ_DEN) + PA_X
    
    PQ = ((MQ - PA_X) * (
        mt.cos(mt.radians(D_AX)) / mt.sin(mt.radians(D_AX)))) + PA_Y
    
    return MQ, PQ


def df_direct_intersection(df: pd.DataFrame, resCol: str, pntAX: str, pntAY: str, pntBX: str, pntBY: str,
                           dir_aq: str, dir_bq: str) -> pd.DataFrame:
    """
    Forward (direct) intersection computed for every row of a DataFrame.

    Parameters
    ----------
    df : pandas.DataFrame
        Data (changed in place).
    resCol : str
        Prefix of the output columns (``<resCol>_M``, ``<resCol>_P``).
    pntAX : str
        Column with M (X) of A.
    pntAY : str
        Column with P (Y) of A.
    pntBX : str
        Column with M of B.
    pntBY : str
        Column with P of B.
    dir_aq : str
        Column with the bearing A→Q (degrees).
    dir_bq : str
        Column with the bearing B→Q (degrees).

    Returns
    -------
    pandas.DataFrame
        ``df``.
    """
    
    import numpy as np
    
    resCol_P = resCol + '_P'
    resCol_M = resCol + '_M'
    
    df[resCol_P] = (
        (df[pntBX] - df[pntAX]) - (df[pntBY] - df[pntAY]) * np.tan(
            np.radians(df[dir_bq]))
    ) / (
        np.tan(np.radians(df[dir_aq])) - np.tan(np.radians(df[dir_bq]))
    ) + df[pntAY]
    
    df[resCol_M] = (
        (df[resCol_P] - df[pntAY]) * np.tan(np.radians(df[dir_aq]))
    ) + df[pntAX]
    
    return df


def df_lateral_intersection(df: pd.DataFrame, resCol: str, pntAX: str, pntAY: str, pntBX: str, pntBY: str,
                           dir_aq: str, dir_bq: str) -> pd.DataFrame:
    """
    Lateral intersection computed for every row of a DataFrame.

    Parameters
    ----------
    df : pandas.DataFrame
        Data (changed in place).
    resCol : str
        Prefix of the output columns (``<resCol>_M``, ``<resCol>_P``).
    pntAX : str
        Column with M (X) of A.
    pntAY : str
        Column with P (Y) of A.
    pntBX : str
        Column with M of B.
    pntBY : str
        Column with P of B.
    dir_aq : str
        Column with the bearing A→Q (degrees).
    dir_bq : str
        Column with the bearing B→Q (degrees).

    Returns
    -------
    pandas.DataFrame
        ``df``.
    """
    
    import numpy as np
    
    resCol_P = resCol + '_P'
    resCol_M = resCol + '_M'
    
    df[resCol_M] = (
        (df[pntBY] - df[pntAY]) - (df[pntBX] - df[pntAX]) * (
            np.cos(np.radians(df[dir_bq])) / np.sin(np.radians(df[dir_bq]))
        )
    ) / (
        (
            np.cos(np.radians(df[dir_aq])) / np.sin(np.radians(df[dir_aq]))
        ) - (
            np.cos(np.radians(df[dir_bq])) / np.sin(np.radians(df[dir_bq]))
        )
    ) + df[pntAX]
    
    df[resCol_P] = ((df[resCol_M] - df[pntAX]) * (
        np.cos(np.radians(df[dir_aq])) / np.sin(np.radians(df[dir_aq]))
    )) + df[pntAY]
    
    return df

