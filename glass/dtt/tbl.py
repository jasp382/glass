"""
Columns to Rows
"""

from __future__ import annotations

from glass.rd import tbl_to_obj
from glass.wt import obj_to_tbl


def cols_to_rows(intbl: str, pk: str, colstoval: str | list[str], colstovalname: str, valcol: str,
                 outtbl: str, sheet: str | int | None = None) -> str:
    """
    Unpivot columns of a table file into rows ``id | name | value`` (see
    :func:`glass.dtt.pd.dagg.df_cols_to_rows_smp`).

    Parameters
    ----------
    intbl : str
        Input table.
    pk : str
        Id column.
    colstoval : str or list of str
        Columns to unpivot.
    colstovalname : str
        Output column with the column names.
    valcol : str
        Output column with the values.
    outtbl : str
        Output table.
    sheet : str or int, optional
        Input sheet.

    Returns
    -------
    str
        ``outtbl``.
    """
    
    from glass.dtt.pd.dagg import df_cols_to_rows_smp

    tdf = tbl_to_obj(intbl, sheet=sheet)

    ndf = df_cols_to_rows_smp(tdf, pk, colstoval, colstovalname, valcol)

    obj_to_tbl(ndf, outtbl)

    return outtbl


def lstval_to_rows(tbl: str, sheet: str | int | None, coltosplit: str, otbl: str, splitchar: str = ';') -> str:
    """
    Split the delimited values of a column so that each value gets its own row.

    Parameters
    ----------
    tbl : str
        Input table.
    sheet : str, int or None
        Input sheet.
    coltosplit : str
        Column with delimited values.
    otbl : str
        Output table.
    splitchar : str, default ';'
        Delimiter.

    Returns
    -------
    str
        ``otbl``.
    """

    from glass.dtt.pd.dagg import col_list_val_to_row

    df = tbl_to_obj(tbl, sheet=sheet)

    df[coltosplit] = df[coltosplit].astype(str)

    df['lst'] = df[coltosplit].str.split(splitchar)

    ndf = col_list_val_to_row(df, 'lst')

    ndf.drop([coltosplit], axis=1, inplace=True)
    ndf.rename(columns={'lst' : coltosplit}, inplace=True)

    ndf = ndf[ndf[coltosplit] != '']

    obj_to_tbl(ndf, otbl)

    return otbl

