"""
Working with sheets
"""

from __future__ import annotations

import xlrd

def get_sheet_obj(xls_obj: xlrd.book.Book, name: str | None = None, index: int | None = None) -> xlrd.sheet.Sheet:
    """
    Get a sheet of an ``xlrd`` workbook by name or index.

    Parameters
    ----------
    xls_obj : xlrd.book.Book
        Workbook.
    name : str, optional
        Sheet name.
    index : int, optional
        Sheet index; wins over ``name``. The first sheet is used when neither is
        given.

    Returns
    -------
    xlrd.sheet.Sheet
        Sheet.
    """
    if name and not index:
        return xls_obj.sheet_by_name(name)
    
    elif not name and index:
        return xls_obj.sheet_by_index(index)
    
    elif name and index:
        return xls_obj.sheet_by_index(index)
    
    elif not name and not index:
        return xls_obj.sheet_by_index(0)


def get_sheet_position(xlsObj: xlrd.book.Book, sheetNames: str | list[str]) -> dict[str, int]:
    """
    Index of sheets of an ``xlrd`` workbook, by name.

    Parameters
    ----------
    xlsObj : xlrd.book.Book
        Workbook.
    sheetNames : str or list of str
        Sheet names.

    Returns
    -------
    dict of {str: int}
        Sheet name -> index.
    """
    
    from glass.pys  import obj_to_lst
    
    names = obj_to_lst(sheetNames)
    
    d = {}
    c = 0
    for sh in xlsObj.sheets():
        if sh.name in names:
            d[sh.name] = c
        
        c += 1
    
    return d

def get_sheetname_by_idx(xlsPath: str, idx: int) -> str:
    """
    Name of the sheet at a given index.

    Parameters
    ----------
    xlsPath : str
        Excel file.
    idx : int
        Sheet index.

    Returns
    -------
    str
        Sheet name.
    """

    from glass.prop.xls import list_sheets
    
    sheetsN = list_sheets(xlsPath)
    
    return sheetsN[idx]


def rename_sheets_replacing(table: str, tobeReplaced: str, replacement: str) -> None:
    """
    Replace a substring in the names of all sheets of an Excel file (Windows
    only, through Excel COM).

    Parameters
    ----------
    table : str
        Excel file (changed in place).
    tobeReplaced : str
        Text to replace.
    replacement : str
        Replacement.
    """
    
    from win32com.client import Dispatch
    
    excelApp               = Dispatch("Excel.Application")
    excelApp.Visible       = 0
    excelApp.DisplayAlerts = False
    
    wbInXls = excelApp.Workbooks.Open(Filename=table)
    
    for sheet in wbInXls:
        name = sheet.Name
        name = name.replace(tobeReplaced, replacement)
        
        sheet.Name = name
    
    wbInXls.Close(SaveChanges=True)
    
    excelApp.Quit()

