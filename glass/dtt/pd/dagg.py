"""
Manage data in Pandas DataFrame
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd


import pandas as pd


def col_list_val_to_row(pndDf: pd.DataFrame, colWithLists: str, geomCol: str | None = None, epsg: int | None = None) -> pd.DataFrame | gpd.GeoDataFrame:
    """
    Explode a column with lists: each list item becomes a new row (other values
    repeated).

    Parameters
    ----------
    pndDf : pandas.DataFrame
        Data.
    colWithLists : str
        Column with lists (scalars are kept as they are).
    geomCol : str, optional
        Geometry column; with ``epsg`` the result is a GeoDataFrame.
    epsg : int, optional
        EPSG code.

    Returns
    -------
    pandas.DataFrame or geopandas.GeoDataFrame
        New data.
    """
    
    def desmembrate(row, row_acc, target_col):
        if type(row[target_col]) != list:
            row_acc.append(row.to_dict())
        
        else:
            for geom in row[target_col]:
                new_row = row.to_dict()
                new_row[target_col] = geom
                row_acc.append(new_row)
    
    new_rows = []
    pndDf.apply(lambda x: desmembrate(
        x, new_rows, colWithLists), axis=1
    )
    
    # Convert again to DataFrame
    if geomCol and epsg:
        from glass.it.pd import df_to_geodf
        
        return df_to_geodf(new_rows, geomCol, epsg)
    
    else:
        return pd.DataFrame(new_rows)


def col_listwlist_to_row(df: pd.DataFrame, col: str, ncols: list[str], geomcol: str | None = None, epsg: int | None = None) -> pd.DataFrame | gpd.GeoDataFrame:
    """
    Explode a column with lists of lists: each inner list becomes a row and its
    items go to new columns.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.
    col : str
        Column with lists of lists (dropped from the result).
    ncols : list of str
        Names of the new columns.
    geomcol : str, optional
        Geometry column; with ``epsg`` the result is a GeoDataFrame.
    epsg : int, optional
        EPSG code.

    Returns
    -------
    pandas.DataFrame or geopandas.GeoDataFrame
        New data.
    """

    def desmembrate(row, row_acc, target_col, _ncols):
        for lst in row[target_col]:
            new_row = row.to_dict()

            for i in range(len(lst)):
                new_row[_ncols[i]] = lst[i]
            
            row_acc.append(new_row)
    
    newr = []
    df.apply(lambda x: desmembrate(x, newr, col, ncols), axis=1)

    # Convert again to DataFrame
    if geomcol and epsg:
        from glass.it.pd import df_to_geodf
        
        ndf = df_to_geodf(newr, geomcol, epsg)
    
    else:
        ndf = pd.DataFrame(newr)
    
    ndf.drop(col, axis=1, inplace=True)

    return ndf


def dfcolstorows(inDf: pd.DataFrame, colField: str, valField: str, colFid: str | None = None) -> pd.DataFrame:
    """
    Unpivot all columns into two columns: column name and value (wide to long).

    Parameters
    ----------
    inDf : pandas.DataFrame
        Data.
    colField : str
        Output column with the original column names.
    valField : str
        Output column with the values.
    colFid : str, optional
        Id column kept in every row.

    Returns
    -------
    pandas.DataFrame
        Long-format data.
    """

    from glass.dtt.mge.pd import merge_df
    
    newDfs = []
    cols = list(inDf.columns.values)
    
    if colFid and colFid in cols:
        cols.remove(colFid)
    
    for col in cols:
        ndf = inDf.copy()
        
        ndf.drop([c for c in cols if c != col], axis=1, inplace=True)
        ndf[colField] = col
        ndf.rename(columns={col : valField}, inplace=True)
        
        newDfs.append(ndf)
    
    res = merge_df(newDfs)
    
    return res


def df_cols_to_rows(inDf: pd.DataFrame, TO_COLS: dict[str, list[str]], col_old_col_name: str,
                    key_old_col_name: str, col_mantain: str | list[str]) -> pd.DataFrame:
    """
    Unpivot groups of parallel columns (e.g. value and class of each indicator)
    into rows.

    Parameters
    ----------
    inDf : pandas.DataFrame
        Data.
    TO_COLS : dict of {str: list of str}
        Output column -> source columns, all lists with the same length (e.g.
        ``{'value': ['ind1', 'ind2'], 'cls': ['ind1_int', 'ind2_int']}``).
    col_old_col_name : str
        Output column with the name of the source column.
    key_old_col_name : str
        Key of ``TO_COLS`` whose column names fill ``col_old_col_name``.
    col_mantain : str or list of str
        Columns kept in every row.

    Returns
    -------
    pandas.DataFrame
        Long-format data.
    """
    
    from glass.pys        import obj_to_lst
    from glass.dtt.mge.pd import merge_df
    
    col_mantain = obj_to_lst(col_mantain)
    newCols     = list(TO_COLS.keys())
    newDfs      = []
    
    for i in range(len(TO_COLS[newCols[0]])):
        ndf = inDf.copy(deep=True)
        
        DROP_COLS = []
        COLS_MANT = col_mantain.copy()
        
        for K in TO_COLS:
            COLS_MANT.append(TO_COLS[K][i])
        
        for col in ndf.columns.values:
            if col not in COLS_MANT:
                DROP_COLS.append(col)
        
        ndf.drop(DROP_COLS, axis=1, inplace=True)
        ndf.rename(columns={TO_COLS[k][i] : k for k in TO_COLS}, inplace=True)
        
        ndf[col_old_col_name] = TO_COLS[key_old_col_name][i]
        
        newDfs.append(ndf)
    
    outDf = merge_df(newDfs)
    
    return outDf


def df_cols_to_rows_smp(df: pd.DataFrame, idcol: str, colstoval: str | list[str], colstovalname: str, valcol: str) -> pd.DataFrame:
    """
    Unpivot some columns into rows ``id | name | value``.

    Parameters
    ----------
    df : pandas.DataFrame
        Data.
    idcol : str
        Id column.
    colstoval : str or list of str
        Columns to unpivot.
    colstovalname : str
        Output column with the column names.
    valcol : str
        Output column with the values.

    Returns
    -------
    pandas.DataFrame
        Long-format data.
    """

    from glass.pys        import obj_to_lst
    from glass.dtt.mge.pd import merge_df
    
    colstoval = obj_to_lst(colstoval)

    dfs = []
    for col in colstoval:
        ndf = df.copy(deep=True)

        dropcols = [
            c for c in ndf.columns.values if c != col and c != idcol
        ]

        ndf.drop(dropcols, axis=1, inplace=True)

        ndf.rename(columns={col : valcol}, inplace=True)

        ndf[colstovalname] = col

        dfs.append(ndf)
    
    result = merge_df(dfs)

    return result

