"""
Manage fields
"""

from __future__ import annotations

from glass.sql.c import sqlcon
from glass.sql.q import q_to_ntbl


"""
Operations
"""
def add_field(db: str, pgtable: str, columns: dict[str, str]) -> None:
    """
    Add columns to a PostgreSQL table.

    Parameters
    ----------
    db : str
        Database.
    pgtable : str
        Table.
    columns : dict of {str: str}
        Column name -> SQL type, e.g. ``{'length_m': 'numeric'}``.

    Raises
    ------
    ValueError
        If ``columns`` is not a dict.
    """
    
    # Verify is columns is a dict
    if type(columns) != dict:
        raise ValueError(
            'columns should be a dict (name as keys; field type as values)'
        )
    
    con = sqlcon(db)
    
    cursor = con.cursor()
    
    cursor.execute("ALTER TABLE {} ADD {};".format(
        pgtable,
        ", ".join(["{} {}".format(x, columns[x]) for x in columns])
    ))
    
    con.commit()
    cursor.close()
    con.close()


def drop_col(db: str, pg_table: str, columns: str | list[str]) -> None:
    """
    Drop columns of a PostgreSQL table.

    Parameters
    ----------
    db : str
        Database.
    pg_table : str
        Table.
    columns : str or list of str
        Columns.
    """
    
    from glass.pys  import obj_to_lst
    
    con = sqlcon(db)
    
    cursor = con.cursor()
    
    columns = obj_to_lst(columns)
    
    cursor.execute('ALTER TABLE {} {};'.format(
        pg_table, ', '.join(['DROP COLUMN {}'.format(x) for x in columns])
    ))
    
    con.commit()
    cursor.close()
    con.close()


def change_field_type(db: str, table: str, fields: dict[str, str], outable: str, cols: str | list[str] | None = None) -> None:
    """
    Create a copy of a table with some columns cast to another type (e.g.
    numbers stored as text).

    Parameters
    ----------
    db : str
        Database.
    table : str
        Input table.
    fields : dict of {str: str}
        Column -> new SQL type.
    outable : str
        Output table.
    cols : str or list of str, optional
        Columns to copy (all if omitted).
    """

    from glass.prop.sql import cols_name
    
    if not cols:
        cols = cols_name(db, table)
    
    else:
        from glass.pys  import obj_to_lst
        
        cols = obj_to_lst(cols)
    
    select_fields = [f for f in cols if f not in fields]
    
    con = sqlcon(db)
    
    # Create new table with the new field with converted values
    cursor = con.cursor()
    
    cursor.execute((
        'CREATE TABLE {} AS SELECT {}, {} FROM {}'
    ).format(
        outable,
        ', '.join(select_fields),
        ', '.join(['CAST({f_} AS {t}) AS {f_}'.format(
            f_=f, t=fields[f]) for f in fields
        ]),
        table
    ))
    
    con.commit()
    cursor.close()
    con.close()


def split_colval_into_cols(db_name: str, table: str, column: str, splitChar: str,
                           new_cols: list[str], new_table: str) -> str:
    """
    Split a text column into several columns (``split_part``) in a new table.

    Parameters
    ----------
    db_name : str
        Database.
    table : str
        Input table.
    column : str
        Text column.
    splitChar : str
        Separator.
    new_cols : list of str
        Names of the new columns (two or more).
    new_table : str
        Output table.

    Returns
    -------
    str
        ``new_table``.

    Raises
    ------
    ValueError
        If ``new_cols`` is not a list with two or more names.
    """

    from glass.prop.sql import cols_name
    
    if type(new_cols) != list:
        raise ValueError(
            'new_cols should be a list'
        )
    
    nr_cols = len(new_cols)
    
    if nr_cols < 2:
        raise ValueError(
            'new_cols should have 2 or more elements'
        )
    
    # Get columns types from table
    tblCols = cols_name(db_name, table)
    
    # SQL construction
    SQL = "SELECT {}, {} FROM {}".format(
        ", ".join(tblCols),
        ", ".join([
            "split_part({}, '{}', {}) AS {}".format(
                column, splitChar, i+1, new_cols[i]
            ) for i in range(len(new_cols))
        ]),
        table
    )
    
    q_to_ntbl(db_name, new_table, SQL, api='psql')
    
    return new_table


def txt_cols_to_col(db: str, inTable: str, columns: str | list[str], strSep: str, newCol: str,
                    outTable: str | None = None) -> str:
    """
    Concatenate text columns into one column (NULLs become empty strings).

    Parameters
    ----------
    db : str
        Database.
    inTable : str
        Input table.
    columns : str or list of str
        Text columns, in order.
    strSep : str
        Separator.
    newCol : str
        New column.
    outTable : str, optional
        Write a new table without the merged columns; otherwise the column is
        added to ``inTable``.

    Returns
    -------
    str
        Table with the new column.

    Raises
    ------
    ValueError
        If a column is not text.
    """
    
    from glass.pys   import obj_to_lst
    from glass.prop.sql import cols_type
    
    mergeCols = obj_to_lst(columns)
    
    tblCols = cols_type(db, inTable, sanitizeColName=None, pyType=False)
    
    for col in mergeCols:
        if tblCols[col] != 'text' and tblCols[col] != 'varchar':
            raise ValueError('{} should be of type text'.format(col))
    
    coalesce = ""
    for i in range(len(mergeCols)):
        if not i:
            coalesce += f"COALESCE({mergeCols[i]}, '')"
        
        else:
            coalesce += f" || '{strSep}' || COALESCE({mergeCols[i]}, '')"
    
    
    if outTable:
        # Write new table
        colsToSelect = [_c for _c in tblCols if _c not in mergeCols]
        
        if not colsToSelect:
            sel = coalesce + " AS {}".format(newCol)
        else:
            sel = "{}, {}".format(
                ", ".join(colsToSelect), coalesce + f" AS {newCol}"
            )
        
        q_to_ntbl(db, outTable, f"SELECT {sel} FROM {inTable}", api='psql')
        
        return outTable
    
    else:
        # Add column to inTable
        from glass.sql.tbl import update_table
        
        add_field(db, inTable, {newCol : 'text'})
        
        update_table(db, inTable, {newCol : coalesce})
        
        return inTable


def col_to_timestamp(db: str, inTbl: str, dayCol: str, hourCol: str, minCol: str, secCol: str,
                     newTimeCol: str, outTbl: str, selColumns: str | list[str] | None = None,
                     whr: str | None = None) -> str:
    """
    Build a timestamp column from day, hour, minute and second columns.

    Parameters
    ----------
    db : str
        Database.
    inTbl : str
        Input table.
    dayCol : str
        Day column (``'YYYY-MM-DD'``).
    hourCol : str
        Hour column.
    minCol : str
        Minute column.
    secCol : str
        Second column.
    newTimeCol : str
        New timestamp column.
    outTbl : str
        Output table.
    selColumns : str or list of str, optional
        Columns to keep (all if omitted).
    whr : str, optional
        SQL condition.

    Returns
    -------
    str
        ``outTbl``.
    """
    
    from glass.pys import obj_to_lst
    
    selCols = obj_to_lst(selColumns)
    
    sql = (
        "SELECT {C}, TO_TIMESTAMP("
            "COALESCE(CAST({day} AS text), '') || ' ' || "
            "COALESCE(CAST({hor} AS text), '') || ':' || "
            "COALESCE(CAST({min} AS text), '') || ':' || "
            "COALESCE(CAST({sec} AS text), ''), 'YYYY-MM-DD HH24:MI:SS'"
        ") AS {TC} FROM {T}{W}"
    ).format(
        C   = "*" if not selCols else ", ".join(selCols),
        day = dayCol, hor=hourCol, min=minCol, sec=secCol,
        TC  = newTimeCol, T=inTbl,
        W   = "" if not whr else " WHERE {}".format(whr)
    )
    
    q_to_ntbl(db, outTbl, sql, api='psql')
    
    return outTbl


def trim_char_in_col(db: str, pgtable: str, cols: str | list[str], trim_str: str, outTable: str,
                     onlyTrailing: bool | None = None, onlyLeading: bool | None = None) -> None:
    """
    Remove a character from the start and/or end of text columns (SQL ``TRIM``)
    into a new table.

    Parameters
    ----------
    db : str
        Database.
    pgtable : str
        Input table.
    cols : str or list of str
        Text columns.
    trim_str : str
        Characters to remove (SQL literal).
    outTable : str
        Output table.
    onlyTrailing : bool, optional
        Trim only the end.
    onlyLeading : bool, optional
        Trim only the start.

    Raises
    ------
    ValueError
        If a column is not text.
    """
    
    from glass.pys   import obj_to_lst
    from glass.prop.sql import cols_type
    
    cols = obj_to_lst(cols)
    
    colsTypes = cols_type(db, pgtable,
        sanitizeColName=None, pyType=False)
    
    for col in cols:
        if colsTypes[col] != 'text' and colsTypes[col] != 'varchar':
            raise ValueError('{} should be of type text'.format(col))
    
    colsToSelect = [_c for _c in colsTypes if _c not in cols]
    
    tail_lead_str = "" if not onlyTrailing and not onlyLeading else \
        "TRAILING " if onlyTrailing and not onlyLeading else \
        "LEADING " if not onlyTrailing and onlyLeading else ""
    
    trimCols = [
        "TRIM({tol}{char} FROM {c}) AS {c}".format(
            c=col, tol=tail_lead_str, char=trim_str
        ) for col in cols
    ]
    
    if not colsToSelect:
        cols_to_select = "{}".format(", ".join(trimCols))
    else:
        cols_to_select = "{}, {}".format(
            ", ".join(colsToSelect), ", ".join(trimCols)
        )
    
    q_to_ntbl(db, outTable,
        f"SELECT {colsToSelect} FROM {pgtable}", api='psql'
    )


def replace_char_in_col(db: str, pgtable: str, cols: str | list[str], match_str: str, replace_str: str, outTable: str) -> str:
    """
    Replace a substring in text columns (SQL ``REPLACE``) into a new table.

    Parameters
    ----------
    db : str
        Database.
    pgtable : str
        Input table.
    cols : str or list of str
        Text columns.
    match_str : str
        Substring to replace.
    replace_str : str
        Replacement.
    outTable : str
        Output table.

    Returns
    -------
    str
        ``outTable``.

    Raises
    ------
    ValueError
        If a column is not text.
    """
    
    from glass.pys   import obj_to_lst
    from glass.prop.sql import cols_type
    
    cols = obj_to_lst(cols)
    
    colsTypes = cols_type(db, pgtable,
        sanitizeColName=None, pyType=False)
    
    for col in cols:
        if colsTypes[col] != 'text' and colsTypes[col] != 'varchar':
            raise ValueError(f'{col} should be of type text')
    
    colsToSelect = [_c for _c in colsTypes if _c not in cols]
    
    colsReplace  = [
        "REPLACE({c}, '{char}', '{nchar}') AS {c}".format(
            c=col, char=match_str, nchar=replace_str
        ) for col in cols
    ]
    
    if not colsToSelect:
        cols_to_select = f"{', '.join(colsReplace)}"
    else:
        cols_to_select = "{}, {}".format(
            ", ".join(colsToSelect), ", ".join(colsReplace))
    
    q_to_ntbl(db, outTable, "SELECT {cols} FROM {tbl}".format(
        cols  = cols_to_select, tbl   = pgtable
    ), api='psql')
    
    return outTable


def substr_to_newcol(db: str, table: str, field: str, newCol: str, idxFrom: int, idxTo: int) -> str:
    """
    Add a text column with a substring of another column.

    Parameters
    ----------
    db : str
        Database.
    table : str
        Table (updated).
    field : str
        Source column.
    newCol : str
        New column.
    idxFrom : int
        First character (1-based).
    idxTo : int
        Number of characters.

    Returns
    -------
    str
        ``table``.
    """
    
    from glass.sql.q import exec_write_q
    
    # Add new field to table
    add_field(db, table, {newCol : "text"})
    
    # Update table
    exec_write_q(db, (
        f"UPDATE {table,} SET {newCol} = "
        f"substring({field} from {idxFrom} for {idxTo}) "
        f"WHERE {newCol} IS NULL"
    ), api='psql')
    
    return table


def add_geomtype_to_col(db: str, table: str, newCol: str, geomCol: str) -> str:
    """
    Add a text column with the geometry type of each row (``ST_GeometryType``).

    Parameters
    ----------
    db : str
        Database.
    table : str
        Table (updated).
    newCol : str
        New column.
    geomCol : str
        Geometry column.

    Returns
    -------
    str
        ``table``.
    """
    
    from glass.sql.q import exec_write_q
    
    # Add new field to table
    add_field(db, table, {newCol : "text"})
    
    exec_write_q(
        db,
        f"UPDATE {table} SET {newCol} = ST_GeometryType({geomCol})",
        api='psql'
    )
    
    return table

