"""
Manage Excel data
"""

from __future__ import annotations

def merge_xlsx(tbl_folder: str | list[str], out_table: str, sheetname: str | None = None) -> str:
    """
    Concatenate all Excel tables of a folder (or list) into one table.

    Parameters
    ----------
    tbl_folder : str or list of str
        Folder or files.
    out_table : str
        Output table.
    sheetname : str, optional
        Output sheet name.

    Returns
    -------
    str
        ``out_table``.
    """
    
    import pandas
    from glass.pys.oss import lst_ff
    from glass.rd      import tbl_to_obj
    from glass.wt      import obj_to_tbl

    if type(tbl_folder) != list:
        tables = lst_ff(tbl_folder, file_format=['.xls', '.xlsx'])
    
    else:
        tables = tbl_folder
    
    dfs = [tbl_to_obj(table) for table in tables]
    
    result = pandas.concat(dfs)
    
    out_table = obj_to_tbl(result, out_table, sheetsName=sheetname)
    
    return out_table


def copy_sheet_to_file(srcFile: str, destFile: str, sheets: str | list[str], newNames: dict[str, str] | None = None) -> None:
    """
    Copy sheets from one Excel file to another (Windows only, through Excel
    COM).

    Parameters
    ----------
    srcFile : str
        Source file.
    destFile : str
        Destination file (created if needed).
    sheets : str or list of str
        Sheets to copy.
    newNames : dict of {str: str}, optional
        Sheet -> new name.
    """
    
    import os
    import xlrd
    from win32com.client import Dispatch
    from glass.tbl.xls.sheet import get_sheet_position
    
    # Get sheets position
    xlsFile    = xlrd.open_workbook(srcFile)
    sheets_pos = get_sheet_position(xlsFile, sheets)
    del xlsFile
    
    # Check if destFile exists
    # Create it if not exists
    if not os.path.exists(destFile):
        from glass.tbl.xls import create_empty_file
        destFile = create_empty_file(destFile, engine="openpyxl")
    
    excelApp = Dispatch("Excel.Application")
    excelApp.Visible = 0
    excelApp.DisplayAlerts = False
    
    wbInXls  = excelApp.Workbooks.Open(Filename=srcFile)
    wbOutXls = excelApp.Workbooks.Open(Filename=destFile)
    
    n_sheet = 1
    for sheet in sheets_pos:
        worksheet = wbInXls.Worksheets(sheets_pos[sheet] + 1)
        
        worksheet.Copy(Before=wbOutXls.Worksheets(n_sheet))
        
        if newNames:
            wbOutXls.Sheets[n_sheet-1].Name = newNames[sheet]
        
        n_sheet += 1
    
    wbInXls.Close(SaveChanges=False)
    wbOutXls.Close(SaveChanges=True)
    
    excelApp.Quit()


def sheets_into_file(xlsFolder: str, outXls: str, intSheets: str) -> str:
    """
    Copy one sheet of each Excel file of a folder into a single file, naming
    each copy after its source file (Windows only).

    Parameters
    ----------
    xlsFolder : str
        Folder.
    outXls : str
        Output file.
    intSheets : str
        Sheet to copy.

    Returns
    -------
    str
        ``outXls``.
    """
    
    from glass.pys.oss       import lst_ff, fprop
    
    xls_s = lst_ff(xlsFolder, file_format=['.xls', '.xlsx'])
    
    for xlsPath in xls_s:
        copy_sheet_to_file(
            xlsPath, outXls, intSheets,
            {intSheets : fprop(xlsPath, 'fn', forceLower=True)}
        )
    
    return outXls