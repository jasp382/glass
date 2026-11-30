"""
Clean table data with arcGIS
"""

from __future__ import annotations

import arcpy


def round_table_values(table: str, decimal_by_col_file: str, outputFile: str) -> str:
    """
    Round the values of each column to the number of decimal places given in an
    Excel file (``COL_NAME | nr_decimal_places``).

    Parameters
    ----------
    table : str
        Input table.
    decimal_by_col_file : str
        Excel file with decimal places per column.
    outputFile : str
        Output table.

    Returns
    -------
    str
        ``outputFile``.
    """
    
    from glass.esri.rd.shp    import shp_to_lyr
    from glass.esri.it import copy_feat
    from glass.esri.prop.cols import type_fields
    from glass.rd            import tbl_to_obj
    
    arcpy.env.overwriteOutput = True
    
    # Get number of decimal places for the values of each column
    places_by_col = tbl_to_obj(
        decimal_by_col_file, sheet=0, output='dict', useFirstColAsIndex=True
    )
    
    PLACES_FIELD = places_by_col[places_by_col.keys()[0]].keys()[0]
    
    # Copy table
    outTable = copy_feat(table, outputFile, gisApi='arcpy')
    
    # Edit copy putting the correct decimal places in each column
    lyr = shp_to_lyr(outTable)
    
    # List table fields
    fields = type_fields(lyr)
    cursor = arcpy.UpdateCursor(lyr)
    for lnh in cursor:
        for col in fields:
            if col in places_by_col:
                if fields[col] == 'Integer' or fields[col] == 'Double' \
                   or fields[col] == 'SmallInteger':
                    value = lnh.getValue(col)
                
                    lnh.setValue(
                        col, 
                        round(value, int(places_by_col[col][PLACES_FIELD]))
                    )
                else:
                    continue
            else:
                print("{} not in {}".format(col, decimal_by_col_file))
        
        cursor.updateRow(lnh)
    
    del lyr
    
    return outputFile


def round_tables_values(fldTables: str, decimal_col_file: str, outFolder: str, table_format: str = '.shp') -> None:
    """
    Run :func:`round_table_values` for every table of a folder.

    Parameters
    ----------
    fldTables : str
        Input folder.
    decimal_col_file : str
        Excel file with decimal places per column.
    outFolder : str
        Output folder (``rnd_<name>``).
    table_format : str, default '.shp'
        Extension of the tables.
    """
    
    import os
    from glass.pys.oss import lst_ff
    
    tables = lst_ff(fldTables, file_format=table_format)
    
    for table in tables:
        round_table_values(
            table, decimal_col_file, os.path.join(
                outFolder, 'rnd_' + os.path.basename(table)
            )
        )

