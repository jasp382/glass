"""
Get Information about the fields in a excel table
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import xlrd


def get_columns_position(sheet_object: xlrd.sheet.Sheet, cols_name: str | list[str]) -> dict[str, int]:
    """
    Find the position of columns (by header) in an ``xlrd`` sheet.

    Parameters
    ----------
    sheet_object : xlrd.sheet.Sheet
        Sheet.
    cols_name : str or list of str
        Column names.

    Returns
    -------
    dict of {str: int}
        Column name -> index.

    Raises
    ------
    ValueError
        If ``cols_name`` is empty.
    """
    
    from glass.pys  import obj_to_lst
    
    cols_name = obj_to_lst(cols_name)
    
    if not cols_name:
        raise ValueError('cols_name should be a string or a list')
    
    
    cols_position = {}
    
    for col in range(sheet_object.ncols):
        name = str(sheet_object.cell(0, col).value)
        if name in cols_name:
            cols_position[name] = col
    
    return cols_position


def get_columns_position_outside_options(sheet_obj: xlrd.sheet.Sheet, cols_name: list[str]) -> dict[str, int]:
    """
    Position of the columns of an ``xlrd`` sheet that are not in a list (empty
    headers excluded).

    Parameters
    ----------
    sheet_obj : xlrd.sheet.Sheet
        Sheet.
    cols_name : list of str
        Columns to exclude.

    Returns
    -------
    dict of {str: int}
        Column name -> index.
    """
    
    cols_position = {}
    
    for col in range(sheet_obj.ncols):
        name = str(sheet_obj.cell(0, col).value)
        if name not in cols_name:
            cols_position[name] = col
    
    if u'' in cols_position.keys():
        del cols_position[u'']
    
    if '' in cols_position.keys():
        del cols_position['']
    
    return cols_position


def col_name(xls_file: str | xlrd.sheet.Sheet, sheet_name: str | None = None, sheet_index: int | None = None) -> list:
    """
    Headers (first row) of an Excel sheet.

    Parameters
    ----------
    xls_file : str or xlrd.sheet.Sheet
        ``.xls`` file or an already open sheet.
    sheet_name : str, optional
        Sheet name.
    sheet_index : int, optional
        Sheet index (first sheet by default).

    Returns
    -------
    list
        Header values.
    """
    
    import xlrd
    from glass.tbl.xls.sheet import get_sheet_obj
    
    try:
        xls = xlrd.open_workbook(xls_file)
    
        sheet = get_sheet_obj(xls, name=sheet_name, index=sheet_index)
    
    except:
        sheet = xls_file
    
    colname = [sheet.cell(0, x).value for x in range(sheet.ncols)]
    
    try:
        xls.release_resources()
    except:
        pass
    
    return colname

