"""
Convert tables between file formats and from databases to files.
"""

from __future__ import annotations


def tbl_to_tbl(intbl: str, out: str, inSheet: str | int | None = None,
               txtDelimiter: str | None = None, inTxtDelimiter: str | None = None,
               inEncoding: str = 'utf-8') -> str:
    """
    Convert a table file into another format.

    Conversions between ``.dbf`` and ``.xlsx`` use ``ogr2ogr``; the others go
    through pandas (:func:`glass.rd.tbl_to_obj` and :func:`glass.wt.obj_to_tbl`).

    Parameters
    ----------
    intbl : str
        Input table.
    out : str
        Output table; the format comes from the extension.
    inSheet : str or int, optional
        Sheet of an Excel/ODS input.
    txtDelimiter : str, optional
        Column separator of a text output.
    inTxtDelimiter : str, optional
        Column separator of a text input.
    inEncoding : str, default 'utf-8'
        Encoding of a text input.

    Returns
    -------
    str
        ``out``.
    """

    from glass.pys.oss import fprop
    from glass.rd import tbl_to_obj
    from glass.wt import obj_to_tbl

    it_f = fprop(intbl, 'ff')
    ot_f = fprop(out, 'ff')

    _i = 1 if it_f == '.dbf' or it_f == '.xlsx' else 0
    _o = 1 if ot_f == '.dbf' or ot_f == '.xlsx' else 0

    if _i and _o:
        from glass.pys     import execmd
        from glass.prop.df import drv_name

        ocmd = execmd((
            f'ogr2ogr --config OGR_XLSX_HEADERS FORCE '
            f'-f "{drv_name(out)}" {out} {intbl} '
        ))
    
    else:
        data = tbl_to_obj(
            intbl, sheet=inSheet,
            encoding_=inEncoding, _delimiter=inTxtDelimiter
        )
    
        out = obj_to_tbl(data, out, delimiter=txtDelimiter)
    
    return out


def db_to_tbl(db: str, tables: str | list[str], outTbl: str, txtDelimiter: str | None = None,
              dbAPI: str = 'psql', outTblF: str | None = None,
              sheetsNames: str | list[str] | None = None, _dbset: str | None = None) -> str:
    """
    Export database tables or queries to table files.

    Parameters
    ----------
    db : str
        Database name (PostgreSQL/MySQL) or file (SQLite).
    tables : str or list of str
        Table names or ``SELECT`` queries; ``'ALL'`` exports every table of the
        ``public`` schema.
    outTbl : str
        Output file. With several tables: an Excel file (one sheet per table,
        requires ``sheetsNames``) or a folder (requires ``outTblF``).
    txtDelimiter : str, optional
        Column separator for text outputs.
    dbAPI : str, default 'psql'
        ``'psql'``, ``'sqlite'`` or ``'mysql'``.
    outTblF : str, optional
        Output extension when ``outTbl`` is a folder (e.g. ``'.csv'``).
    sheetsNames : str or list of str, optional
        Excel sheet names, one per table.
    _dbset : str, optional
        Connection profile in ``glass/cons/con-postgresql.json``.

    Returns
    -------
    str
        ``outTbl``.

    Raises
    ------
    ValueError
        If the combination of ``tables``, ``outTbl`` and ``outTblF`` is not
        valid.
    """
    
    import os
    from glass.pys   import obj_to_lst
    from glass.sql.q import q_to_obj
    from glass.wt    import obj_to_tbl
    
    if tables == 'ALL':
        from glass.prop.sql import lst_tbl
        
        tables = lst_tbl(db, schema='public', excludeViews=True, api=dbAPI)
    else:
        tables = obj_to_lst(tables)
    
    sheetsNames = obj_to_lst(sheetsNames)
    
    outTblF = None if not outTblF else outTblF \
        if outTblF[0] == '.' else '.' + outTblF
    
    if len(tables) > 1:
        if not sheetsNames:
            if not os.path.isdir(outTbl) or not outTblF:
                raise ValueError((
                    "When tables has more than one table, "
                    "outTbl must be dir and outTblF must be specified"
                ))
    
    elif len(tables) == 1:
        if os.path.isdir(outTbl) and outTblF:
            outTbl = os.path.join(outTbl, tables[0] + outTblF)
        
        elif os.path.isdir(outTbl) and not outTblF:
            raise ValueError((
                'We find only a table to export and outTbl is a dir. '
                'Please give a path to a file or specify the table format '
                'using outTblF format'
            ))
        
        else:
            outTbl = outTbl
    
    else:
        raise ValueError(
            "tables value is not valid"
        )   
    
    DFS = [q_to_obj(db, t if t.startswith(
        "SELECT") else f"SELECT * FROM {t}",
        db_api=dbAPI, dbset='default' if not _dbset else _dbset
    ) for t in tables]
    
    if os.path.splitext(outTbl)[1] != '':
        from glass.pys.oss import fprop
        
        ff = fprop(outTbl, 'ff')
        
        if ff == '.xlsx' or ff == '.xls':
            obj_to_tbl(
                DFS, outTbl,
                sheetsName=sheetsNames, sanitizeUtf8=None
            )
            
            return outTbl
    
    for i in range(len(DFS)):
        obj_to_tbl(
            DFS[i],
            outTbl if len(DFS) == 1 else os.path.join(
                outTbl, tables[i] + outTblF
            ),
            delimiter=txtDelimiter,
            sheetsName=sheetsNames
        )
    
    return outTbl


"""
To XLS
"""

def dict_to_xls(dataDict: dict[object, dict], xlsout_path: str, outSheet: str) -> str:
    """
    Write a dict of rows to an ``.xls`` file (with ``xlwt``).

    Parameters
    ----------
    dataDict : dict
        ``{row_id: {column: value, ...}, ...}``. Columns are taken from the
        first row; row ids go to a first column named ``ID``.
    xlsout_path : str
        Output ``.xls`` file.
    outSheet : str
        Sheet name.

    Returns
    -------
    str
        ``xlsout_path``.
    """

    import xlwt

    out_xls = xlwt.Workbook()
    new_sheet = out_xls.add_sheet(outSheet)

    # Write Columns Titles
    new_sheet.write(0, 0, 'ID')
    l = 0
    COLUMNS_ORDER = []

    for fid in dataDict:
        if not l:
            c = 1
            for col in dataDict[fid]:
                COLUMNS_ORDER.append(col)
                new_sheet.write(l, c, col)
                c+=1
            l += 1
        else:
            break

    # Write data - Columns are written by the same order
    for fid in dataDict:
        new_sheet.write(l, 0, fid)

        c = 1
        for col in COLUMNS_ORDER:
            new_sheet.write(l, c, dataDict[fid][col])
            c+=1
        l+=1

    # Save result
    out_xls.save(xlsout_path)
    
    return xlsout_path

