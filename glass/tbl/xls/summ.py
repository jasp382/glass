"""
Summarize things
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import xlrd



def list_unique_values_column(sheet_obj: xlrd.sheet.Sheet, col_position: int) -> list:
    """
    Distinct non-empty values of a column of an ``xlrd`` sheet (header row
    skipped), in order of appearance.

    Parameters
    ----------
    sheet_obj : xlrd.sheet.Sheet
        Sheet.
    col_position : int
        Column index.

    Returns
    -------
    list
        Distinct values.
    """
    
    l = []
    for line in range(1, sheet_obj.nrows):
        value = sheet_obj.cell(line, col_position).value
        if value not in l:
            l.append(value)
    
    while u'' in l:
        l.remove(u'')
    
    while '' in l:
        l.remove('')
    
    return l


def count_values_column(sheet_obj: xlrd.sheet.Sheet, col_pos: int, ref_values: list | None = None) -> dict:
    """
    Count the occurrences of each value of a column of an ``xlrd`` sheet.

    Parameters
    ----------
    sheet_obj : xlrd.sheet.Sheet
        Sheet.
    col_pos : int
        Column index.
    ref_values : list, optional
        Count only these values.

    Returns
    -------
    dict
        Value -> count.
    """
    
    result = {}
    
    for row in range(1, sheet_obj.nrows):
        val = sheet_obj.cell(row, col_pos).value
        
        if ref_values:
            if val in ref_values:
                if val not in result.keys():
                    result[val] = 1
                else:
                    result[val] += 1
        
        else:
            if val not in result.keys():
                result[val] = 1
            else:
                result[val] += 1
    
    return result


def count_values_column_if_entity_exists(sheet_obj: xlrd.sheet.Sheet, col_pos: int, entities: list,
                                         ref_values: list | None = None, entitie_col: int = 0) -> dict:
    """
    Count the occurrences of each value of a column, only in rows whose entity
    is in a list.

    Parameters
    ----------
    sheet_obj : xlrd.sheet.Sheet
        Sheet.
    col_pos : int
        Column index.
    entities : list
        Entities to consider.
    ref_values : list, optional
        Count only these values.
    entitie_col : int, default 0
        Index of the entity column.

    Returns
    -------
    dict
        Value -> count.
    """
    result = {}
    
    for row in range(1, sheet_obj.nrows):
        val = sheet_obj.cell(row, col_pos).value
        entity = sheet_obj.cell(row, entitie_col).value
        
        if ref_values:
            if val in ref_values and entity in entities:
                if val not in result.keys():
                    result[val] = 1
                else:
                    result[val] += 1
        else:
            if entity in entities:
                if val not in result.keys():
                    result[val] = 1
                else:
                    result[val] += 1
    
    return result


def count_values_column_by_entity_property(sheet_obj: xlrd.sheet.Sheet, col_pos: int, __property: object,
                                           entities: dict, ref_values: list, entitie_col: int = 0) -> dict:
    """
    Count the occurrences of values of a column, only in rows whose entity has a
    given property.

    Parameters
    ----------
    sheet_obj : xlrd.sheet.Sheet
        Sheet.
    col_pos : int
        Column index.
    __property : object
        Property value to match.
    entities : dict
        Entity -> property; rows of other entities are ignored.
    ref_values : list
        Values to count.
    entitie_col : int, default 0
        Index of the entity column.

    Returns
    -------
    dict
        Value -> count.
    """
    
    result = {}
    
    for row in range(1, sheet_obj.nrows):
        val = sheet_obj.cell(row, col_pos).value
        entity = sheet_obj.cell(row, entitie_col).value
        
        if entity in entities.keys():
            if __property == entities[entity]:
                if val in ref_values:
                    if val not in result.keys():
                        result[val] = 1
                    else:
                        result[val] += 1
    
    return result

