"""
Columns
"""

from __future__ import annotations

import arcpy


def add_col(tbl: str, name: str, fld_type: str, length: int | str, precision: int | str = "") -> str:
    """
    Add a field (``AddField``).

    Parameters
    ----------
    tbl : str
        Table or layer.
    name : str
        Field name.
    fld_type : str
        Type (``TEXT``, ``SHORT``, ``LONG``, ``DOUBLE``...).
    length : int or str
        Length.
    precision : int or str, default ""
        Precision.

    Returns
    -------
    str
        Updated table.
    """

    nlyr = arcpy.management.AddField(
        in_table=tbl, field_name=name,
        field_type=fld_type, field_length=length
    )[0]

    return nlyr



def cols_calc(table: str, fld: str, expression: str, newcols: dict | None = None, code: str | None = None) -> str:
    """
    Field calculator with a Python 3 expression (``CalculateField``).

    Parameters
    ----------
    table : str
        Table or layer.
    fld : str
        Field to calculate.
    expression : str
        Expression.
    newcols : dict, optional
        Create the field first: ``{'TYPE', 'LENGTH', 'PRECISION'}``.
    code : str, optional
        Code block.

    Returns
    -------
    str
        Updated table.
    """
    
    if newcols:
        table = add_col(
            table, fld, newcols["TYPE"],
            newcols["LENGTH"], newcols["PRECISION"]
        )

    nlyr = arcpy.management.CalculateField(
        in_table=table, field=fld,
        expression=expression,
        expression_type="PYTHON3",
        code_block=code
    )[0]

    return nlyr


def rename_col(tbl: str, col: str, new_name: str) -> str:
    """
    Rename a field (``AlterField``).

    Parameters
    ----------
    tbl : str
        Table.
    col : str
        Field.
    new_name : str
        New name.

    Returns
    -------
    str
        Updated table.
    """

    nlyr = arcpy.management.AlterField(
        tbl, col, new_name, new_name
    )[0]

    return nlyr


def del_field(tbl: str, drop_fields: str | list[str], table_format: str | None = None) -> None:
    """
    Delete fields from a table, or from every table of a folder.

    Parameters
    ----------
    tbl : str
        Table or folder.
    drop_fields : str or list of str
        Fields.
    table_format : str, optional
        Extension of the tables when ``tbl`` is a folder.

    Raises
    ------
    ValueError
        If ``drop_fields`` is invalid.
    """
    
    import os
    from glass.pys import obj_to_lst
    
    try:
        if os.path.isdir(tbl):
            from glass.pys.oss import lst_ff
        
            tables = lst_ff(tbl, file_format=table_format)
        else:
            tables = [tbl]
    except:
        tables = [tbl]
    
    drop_fields = obj_to_lst(drop_fields)
    
    if not drop_fields:
        raise ValueError('drop_fields should be a string or a list of strings')
    
    for tbl in tables:
        arcpy.DeleteField_management(tbl, drop_fields)


def get_field_type_str(field_type: str) -> str:
    """
    Convert an ArcPy field type (``String``, ``Integer``...) to the keyword used
    by ``AddField``.

    Parameters
    ----------
    field_type : str
        Type returned by ``ListFields``.

    Returns
    -------
    str
        AddField type.
    """
    return "TEXT" if field_type == 'String' \
        else "SHORT" if field_type == 'Integer' else \
        "TEXT"


def get_fields_properties(tbl: str, fields: str | list[str] | None = None) -> dict[str, dict]:
    """
    Length and type of the fields of a table.

    Parameters
    ----------
    tbl : str
        Table.
    fields : str or list of str, optional
        Fields (all by default).

    Returns
    -------
    dict
        Field -> ``{'LENGTH', 'TYPE'}``.
    """
    
    fields = [fields] if type(fields) == str \
        else fields if type(fields) == list else None
    
    if not fields:
        d = {
            str(f.name) : {
                'LENGTH' : f.length,
                'TYPE'   : f.type
            } for f in arcpy.ListFields(tbl)
        }
    
    else:
        d = {
            str(f.name) : {
                'LENGTH' : f.length,
                'TYPE'   : f.type
            } for f in arcpy.ListFields(tbl) if f in fields
        }
    
    return d
    

def copy_fields(srcLyr: str, destLyr: str) -> None:
    """
    Create in a layer the fields of another layer (except FID and Shape).

    Parameters
    ----------
    srcLyr : str
        Source layer.
    destLyr : str
        Destination layer.
    """
    
    inFields = get_fields_properties(srcLyr)
    
    for field in inFields:
        if field == 'FID' or field == 'Shape':
            continue
        
        FIELD_TYPE = 'TEXT' if inFields[field]['TYPE'] == 'String' else \
            'INTEGER' if inFields[field]['TYPE'] == 'Integer' or \
            inFields[field]['TYPE'] == 'SmallInteger' else \
            'DOUBLE' if inFields[field]['TYPE'] == 'Double' else 'TEXT'
        
        add_col(
            destLyr, field,
            FIELD_TYPE,
            inFields[field]['LENGTH']
        )


"""
Table statistics and values
"""

def field_statistics(shp: str, fld: str, STATS: str | list[str]) -> object:
    """
    Statistics of a field (Summary Statistics).

    Parameters
    ----------
    shp : str
        Table or layer.
    fld : str
        Field.
    STATS : str or list of str
        ``SUM``, ``MEAN``, ``MIN``, ``MAX``, ``RANGE``, ``STD``, ``COUNT``,
        ``FIRST``, ``LAST``.

    Returns
    -------
    object
        Value, or list of values in the order of ``STATS``.
    """
    
    STATS = [STATS] if type(STATS) != list else STATS
    
    c = arcpy.SearchCursor(shp)
    VAL = [float(l.getValue(fld)) for l in c]
    
    for i in range(len(STATS)):
        if STATS[i] == 'SUM':
            STATS[i] = sum(VAL)
        
        if STATS[i] == 'MIN':
            STATS[i] = min(VAL)
        
        if STATS[i] == 'MAX':
            STATS[i] = max(VAL)
        
        if STATS[i] == 'MEAN':
            STATS[i] = sum(VAL) / len(VAL)
    
    return STATS if len(STATS) > 1 else STATS[0]


def distint_values_column(shp: str, field: str) -> list:
    """
    Distinct values of a field.

    Parameters
    ----------
    shp : str
        Table or layer.
    field : str
        Field.

    Returns
    -------
    list
        Values.
    """
    
    values = []
    cs = arcpy.SearchCursor(shp)
    for line in cs:
        if line.getValue(field) not in values:
            values.append(line.getValue(field))
    
    return values


def get_equal_int(shp: str, field: str, nr_cls: int, roundNr: int = 1) -> list[float]:
    """
    Equal-interval breaks of a field.

    Parameters
    ----------
    shp : str
        Table or layer.
    field : str
        Field.
    nr_cls : int
        Number of classes.
    roundNr : int, default 1
        Decimal places.

    Returns
    -------
    list of float
        Breaks.
    """
    
    import os
    from glass.esri.stats import summary
    
    arcpy.env.overwriteOutput = True
    
    # Get maximum and minimum
    stat_tbl = summary(
        shp, 
        os.path.splitext(shp)[0] + '_stat.dbf',
        [[field, 'MAX'], [field, 'MIN']]
    )
    
    cursor = arcpy.SearchCursor(stat_tbl)
    l = cursor.next()
    while l:
        __max = float(l.getValue(f'MAX_{field[:6]}'))
        __min = l.getValue(f'MIN_{field[:6]}')
        l = cursor.next()
    
    int_break = (__max - __min) / float(nr_cls)
    
    breaks = [round(__min, roundNr)]
    for i in range(1, nr_cls + 1):
        breaks.append(round(breaks[i-1] + int_break, roundNr))
    
    return breaks

