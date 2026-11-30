"""
XLS To Something Data Structure
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import xlrd


import pandas


def xlstimedelta_to_pddf(inXls: str, timecol: str | int, sheet_name: str | None = None,
                         sheet_index: int | None = None,
                         columnsToMantain: str | list[str] | None = None) -> pandas.DataFrame:
    """
    Read an ``.xls`` sheet into a DataFrame, converting an Excel time column to
    ``datetime.timedelta``.

    Parameters
    ----------
    inXls : str
        ``.xls`` file.
    timecol : str or int
        Time column (name or index).
    sheet_name : str, optional
        Sheet name.
    sheet_index : int, optional
        Sheet index.
    columnsToMantain : str or list of str, optional
        Columns to read (all by default).

    Returns
    -------
    pandas.DataFrame
        Data.
    """
    
    import datetime; import xlrd; from xlrd import xldate_as_tuple
    from glass.pys          import obj_to_lst
    from glass.tbl.xls.sheet import get_sheet_obj
    from glass.tbl.xls.fld   import col_name, get_columns_position
    
    __xls = xlrd.open_workbook(inXls)
    sheet = get_sheet_obj(__xls, name=sheet_name, index=sheet_index)
    
    # Get Cols name
    COLS_NAME = col_name(sheet) if not columnsToMantain else \
        obj_to_lst(columnsToMantain)
    
    if type(timecol) != int:
        if timecol not in COLS_NAME:
            COLS_NAME.append(timecol)
    
    # Get Cols position
    COLS_POS = get_columns_position(sheet, COLS_NAME)
    POS_COLS = COLS_POS.values()
    
    if type(timecol) == int:
        COL_TIME_POSITION = timecol
    else:
        COL_TIME_POSITION = COLS_POS[timecol]
    
    data = []
    for row in range(1, sheet.nrows):
        l_col = []
        for col in range(sheet.ncols):
            if col not in POS_COLS:
                continue
            
            if col == COL_TIME_POSITION:
                tt = xldate_as_tuple(
                    sheet.cell(row, col).value, __xls.datemode)
                
                l_col.append(datetime.timedelta(
                    weeks=tt[1], days=tt[2], hours=tt[3],
                    minutes=tt[4], seconds=tt[5]
                ))
            
            else:
                l_col.append(sheet.cell(row, col).value)
        
        data.append(l_col)
    
    df = pandas.DataFrame(data, columns=COLS_NAME)
    
    return df


def xls_to_dict_ktuple(xls: str, sheet_name: str | None = None, sheet_index: int | None = None) -> dict[tuple, dict]:
    """
    Read an ``.xls`` sheet into a dict keyed by the values of the first two
    columns.

    Parameters
    ----------
    xls : str
        ``.xls`` file.
    sheet_name : str, optional
        Sheet name.
    sheet_index : int, optional
        Sheet index.

    Returns
    -------
    dict of {tuple: dict}
        ``(col0, col1)`` -> {header: value} for the remaining columns.
    """
    
    import xlrd
    from glass.tbl.xls.sheet import get_sheet_obj
    
    __xls = xlrd = open_workbook(xls)
    
    sheet = get_sheet_obj(__xls, sheet_name, sheet_index)
    
    cname = {
        (sheet.cell(i,0).value, sheet.cell(i, 1).value) : {
            sheet.cell(0, e).value : sheet.cell(i, e).value for e in range(
                2, sheet.ncols)
        } for i in range(1, sheet.nrows)
    }
    
    __xls.release_resources()
    
    return cname


def get_unit_attributes(sheet_obj: xlrd.sheet.Sheet, entities_pos: int, fields: dict[str, int]) -> dict:
    """
    Attributes of each entity of an ``xlrd`` sheet (first row of each entity).

    Parameters
    ----------
    sheet_obj : xlrd.sheet.Sheet
        Sheet.
    entities_pos : int
        Index of the entity column.
    fields : dict of {str: int}
        Field name -> column index.

    Returns
    -------
    dict
        Entity -> {field: value}; empty ids are dropped.
    """
    
    unit_attributes = {}
    for line in range(1, sheet_obj.nrows):
        entitie_id = sheet_obj.cell(line, entities_pos).value
        if entitie_id not in unit_attributes.keys():
            attributes = {}
            for field in fields:
                attributes[field] = sheet_obj.cell(line, fields[field]).value
            unit_attributes[entitie_id] = attributes
    
    if u'' in unit_attributes.keys():
        del unit_attributes[u'']
    
    if '' in unit_attributes.keys():
        del unit_attributes['']    
    
    return unit_attributes


"""
Deal with SpreadSheets with time values
"""

def duration_by_entity_and_pairs(inXls: str, sheet_name: str | None = None, sheet_index: int | None = None) -> dict:
    """
    Read a table ``ENTITY | ORIGIN | DESTINATION | DURATION`` into a dict of
    durations by entity and origin/destination pair.

    Parameters
    ----------
    inXls : str
        ``.xls`` file (columns in that order, duration as Excel time).
    sheet_name : str, optional
        Sheet name.
    sheet_index : int, optional
        Sheet index.

    Returns
    -------
    dict
        Entity -> {(origin, destination): datetime.timedelta}.
    """
    
    import xlrd; import datetime
    from xlrd    import xldate_as_tuple
    from glass.tbl.xls.sheet import get_sheet_obj
    
    __xls = xlrd.open_workbook(inXls)
    sheet = get_sheet_obj(__xls, name=sheet_name, index=sheet_index)
    
    d = {}
    for row in range(1, sheet.nrows):
        ENTITY     = sheet.cell(row, 0).value
        PAIR_A     = sheet.cell(row, 1).value
        PAIR_B     = sheet.cell(row, 2).value
        TIME_TUPLE = xldate_as_tuple(sheet.cell(row, 3).value, __xls.datemode)
        
        VAL_AS_TIMEDELTA = datetime.timedelta(
            weeks=TIME_TUPLE[1], days=TIME_TUPLE[2], hours=TIME_TUPLE[3],
            minutes=TIME_TUPLE[4], seconds=TIME_TUPLE[5]
        )
        
        if ENTITY not in d:
            d[ENTITY] = {(PAIR_A, PAIR_B) : VAL_AS_TIMEDELTA}
        else:
            d[ENTITY][(PAIR_A, PAIR_B)] = VAL_AS_TIMEDELTA
    
    return d

