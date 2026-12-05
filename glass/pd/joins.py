"""
Join DF's
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


def join_dfs(df_a: pd.DataFrame, df_b: pd.DataFrame, colA: str | list[str], colB: str | list[str],
             onlyCombinations: bool = True) -> pd.DataFrame:
    """
    Join two DataFrames by columns or by index.

    Parameters
    ----------
    df_a : pandas.DataFrame
        Left table.
    df_b : pandas.DataFrame
        Right table.
    colA : str or list of str
        Key column(s) of ``df_a``, or ``'index'``.
    colB : str or list of str
        Key column(s) of ``df_b``, or ``'index'``.
    onlyCombinations : bool, default True
        Inner join if True, outer join otherwise.

    Returns
    -------
    pandas.DataFrame
        Joined table.
    """
    
    from glass.pys  import obj_to_lst
    
    _HOW_ = 'inner' if onlyCombinations else 'outer'
    
    if colA == 'index' and colB == 'index':
        newDf = df_a.merge(
            df_b, how=_HOW_, left_index=True, right_index=True
        )
    
    elif colA == 'index' and colB != 'index':
        newDf = df_a.merge(
            df_b, how=_HOW_, left_index=True,
            right_on=obj_to_lst(colB)
        )
    
    elif colA != 'index' and colB == 'index':
        newDf = df_a.merge(
            df_b, how=_HOW_, left_on=obj_to_lst(colA),
            right_index=True
        )
    
    else:
        newDf = df_a.merge(
            df_b, how=_HOW_, left_on=obj_to_lst(colA),
            right_on=obj_to_lst(colB)
        )
    
    return newDf


def sum_field_of_two_tables(df_one: pd.DataFrame, join_field_one: str, df_two: pd.DataFrame,
                            join_field_two: str, field_to_sum: str) -> pd.DataFrame:
    """
    Outer join two tables by id and add the values of a column present in both
    (missing values count as 0).

    Parameters
    ----------
    df_one : pandas.DataFrame
        First table.
    join_field_one : str
        Id column of ``df_one``.
    df_two : pandas.DataFrame
        Second table (renamed in place).
    join_field_two : str
        Id column of ``df_two``.
    field_to_sum : str
        Column to add.

    Returns
    -------
    pandas.DataFrame
        Ids of both tables with the summed column.

    Examples
    --------
    Ids 0-3 with values 10, 11, 13, 10 and ids 0, 1, 2, 4 with values 10, 9, 17,
    15 give ids 0-4 with 20, 20, 30, 10, 15.
    """
    
    df_two.rename(columns={field_to_sum : 'sum_pro'}, inplace=True)
    
    if join_field_two == join_field_one:
        df_two.rename(columns={join_field_two : 'id_table_two'}, inplace=True)
        
        join_field_two = 'id_table_two'
    
    result = df_one.merge(
        df_two, how='outer', left_on=join_field_one, right_on=join_field_two
    )
    
    result.fillna(0, inplace=True)
    
    result[field_to_sum] = result[field_to_sum] + result['sum_pro']
    
    result[join_field_one] = result[join_field_one].mask(
        result[join_field_one] == 0, result[join_field_two]
    )
    
    result.drop(join_field_two, axis=1, inplace=True)
    result.drop('sum_pro', axis=1, inplace=True)
    
    return result


def combine_dfs(mainDf: pd.DataFrame, joinDfs: pd.DataFrame | list[pd.DataFrame], int_col: str) -> pd.DataFrame:
    """
    Outer join one or more tables to a main table by a column with the same
    name, filling missing values with 0.

    Parameters
    ----------
    mainDf : pandas.DataFrame
        Main table.
    joinDfs : pandas.DataFrame or list of pandas.DataFrame
        Tables to join (renamed in place).
    int_col : str
        Key column present in every table.

    Returns
    -------
    pandas.DataFrame
        Combined table.
    """
    
    joinDfs = [joinDfs] if type(joinDfs) != list else joinDfs
    join_field = 'id_entity'
    
    for jdf in joinDfs:
        jdf.rename(columns={int_col : join_field}, inplace=True)
    
        mainDf = mainDf.merge(
            jdf, how='outer',
            left_on=int_col, right_on=join_field
        )
        
        mainDf.fillna(0, inplace=True)
        
        mainDf[int_col] = mainDf[int_col].mask(mainDf[int_col] == 0, mainDf[join_field])
        
        mainDf.drop(join_field, axis=1, inplace=True)
    
    return mainDf

