"""
Excel workbook properties.
"""

from __future__ import annotations

# Excel files Properties

import pandas as pd

def list_sheets(xlsPath: str, api: str = 'pandas') -> list[str]:
    """
    List the sheet names of an Excel workbook.

    Parameters
    ----------
    xlsPath : str
        Workbook path.
    api : str, default 'pandas'
        ``'pandas'``; any other value uses ``xlrd`` (``.xls`` only).

    Returns
    -------
    list of str
        Sheet names.
    """

    if api != 'pandas':
        import xlrd
    
        xlsFile = xlrd.open_workbook(xlsPath)
    
        sheets = [sheet.name for sheet in xlsFile.sheets()]
    
        return sheets

    else:
        tbl = pd.ExcelFile(xlsPath)

        return tbl.sheet_names


def cols_by_sheets(xlsx: str) -> dict[str, list[str]]:
    """
    List the column names of each sheet of an Excel workbook.

    Parameters
    ----------
    xlsx : str
        Workbook path.

    Returns
    -------
    dict of {str: list of str}
        Sheet name -> column names. Empty sheets are omitted.
    """

    df = pd.read_excel(xlsx, sheet_name=None)
    sheet_names = list_sheets(xlsx)

    sheets_cols = {}
    for sheet in sheet_names:
        if sheet in df.keys():
            col_names = df[sheet].columns.to_list()

            if col_names:
                sheets_cols[sheet] = col_names
    
    return sheets_cols

