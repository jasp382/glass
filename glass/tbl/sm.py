"""
Summarize tables
"""

from __future__ import annotations

def summarize_table_fields(table: str, outFld: str, fld_name_fld_name: str | None = None) -> None:
    """
    Write the distinct values of each field of a vector/table file to one
    ``.dbf`` per field (``ogr2ogr`` with SQLite dialect).

    Parameters
    ----------
    table : str
        Input file.
    outFld : str
        Output folder (created if needed).
    fld_name_fld_name : str, optional
        Extra column to include in every output (e.g. a name column).
    """
    
    import os
    from glass.pys      import execmd
    from glass.pys.oss  import mkdir
    from glass.prop.col import lst_cols
    
    # List table fields:
    fields = lst_cols(table)

    # Get table name
    tbl = os.path.splitext(os.path.basename(table))[0]
    
    # For each field, query data to summarize the values in the field
    cmd = 'ogr2ogr {o} {i} -dialect sqlite -sql "{s};"'
    
    if not os.path.exists(outFld):
        mkdir(outFld)
    
    for field in fields:
        outTbl = os.path.join(outFld, f'{field}.dbf')

        f_ = '' if not fld_name_fld_name else f'{fld_name_fld_name}, '

        sql = f'SELECT {f_}{field} FROM {tbl} GROUP BY {field}'
        
        outcmd = execmd(cmd.format(i=table, o=outTbl, s=sql))

