"""
Sanitize values in a Excel table
"""

from __future__ import annotations


def split_attr(xls_path: str, sheet: str, interest_column: str, rule: str, out_path: str, overwrite: bool | None = None) -> None:
    """
    Split the values of a column by a separator into ``<col>_1`` and ``<col>_2``
    (only the first two parts are kept).

    Parameters
    ----------
    xls_path : str
        Input Excel file (id in the first column).
    sheet : str
        Sheet.
    interest_column : str
        Column to split.
    rule : str
        Separator, e.g. ``', '``.
    out_path : str
        Output Excel file.
    overwrite : bool, optional
        Delete ``out_path`` first.

    Examples
    --------
    With ``rule=", "``, ``"R. xxx, 145"`` gives ``"R. xxx"`` and ``"145"``.
    """
    
    import xlrd
    from glass.rd   import tbl_to_obj
    from glass.pys.oss import del_file
    from glass.it   import dict_to_xls
    
    if overwrite:
        del_file(out_path)

    # XLS data to dict
    data = tbl_to_obj(
        xls_path, sheet=sheet, useFirstColAsIndex=True, output='dict'
    )

    # Split interest_column (attribute)
    for fid in data:
        for col in data[fid]:
            if str(col) == str(interest_column):
                str_lst = data[fid][col].split(rule)

        data[fid][interest_column+'_1'] = str_lst[0]
        data[fid][interest_column+'_2'] = str_lst[1] if len(str_lst) > 1 else ''

    # Write data in a new file
    dict_to_xls(data, out_path, sheet)


def replace_char(xls_path: str, interest_columns: str | list[str], charToReplace: str, _replacement: str,
                 outXls: str, sheet: str | None = None) -> None:
    """
    Replace a substring in some columns of an Excel table; the changed cells are
    also written to ``<outXls>_meta.xls``.

    Parameters
    ----------
    xls_path : str
        Input Excel file (id in the first column).
    interest_columns : str or list of str
        Columns to change.
    charToReplace : str
        Text to replace.
    _replacement : str
        Replacement.
    outXls : str
        Output Excel file.
    sheet : str, optional
        Sheet.

    Raises
    ------
    ValueError
        If ``interest_columns`` is not a str or list.
    """
    
    import os
    from glass.rd      import tbl_to_obj
    from glass.it      import dict_to_xls
    from glass.tbl.xls.fld import col_name
    
    interest_columns = [interest_columns] if type(interest_columns) == str else \
        interest_columns if type(interest_columns) == list else None
    
    if not interest_columns:
        raise ValueError(
            'interest_columns should be a list or a string'
        )
    
    # XLS data to dict
    data = tbl_to_obj(
        xls_path, sheet_name=sheet, useFirstColAsIndex=True, output='dict'
    )
    
    # Get Order Values
    COLUMNS_BY_ORDER = col_name(xls_path, sheet_name=sheet)
    
    # Store and map changes
    changes = {}
    
    # Replace values
    for fid in data:
        for col in interest_columns:
            if charToReplace in data[fid][col]:
                repObj = data[fid][col].replace(charToReplace, _replacement)
                data[fid][col] = repObj
                                
                if fid not in changes:
                    changes[fid] = {col : data[fid][col]}
                else:
                    changes[fid][col].update({col: data[fid][col]})
    
    # Write data
    # TODO: Write output file by order
    outsheet_name = sheet if sheet else os.path.splitext(os.path.basename(outXls))[0]
    dict_to_xls(data, outXls, outsheet_name)
    dict_to_xls(
        changes,
        os.path.splitext(outXls)[0] + '_meta.xls',
        outsheet_name
    )


def identify_cells_with_char(xls: str, sheetname: str, col_id: str, col_interest: str,
                             interest_char: str, output: str) -> None:
    """
    Write to a new ``.xls`` the id and value of the rows whose column of
    interest contains a substring.

    Parameters
    ----------
    xls : str
        Input ``.xls`` file.
    sheetname : str
        Sheet.
    col_id : str
        Id column.
    col_interest : str
        Column to search.
    interest_char : str
        Substring.
    output : str
        Output ``.xls`` file.
    """
    
    import xlrd;          import xlwt
    from glass.tbl.xls.fld import get_columns_position
    
    __xls = xlrd.open_workbook(xls)
    sheet = __xls.sheet_by_name(sheetname)
    
    cols_position = get_columns_position(sheet, [col_id, col_interest])
    
    out_xls = xlwt.Workbook()
    new_sheet = out_xls.add_sheet(sheetname)
    
    new_sheet.write(0, 0, col_id)
    new_sheet.write(0, 1, col_interest)
    
    Nrow = 1
    for row in range(1, sheet.nrows):
        val = sheet.cell(row, cols_position[col_interest]).value
        
        if interest_char in val:
            new_sheet.write(Nrow, 0, sheet.cell(row, cols_position[col_id]).value)
            new_sheet.write(Nrow, 1, val)
            Nrow+=1
    
    out_xls.save(output)

