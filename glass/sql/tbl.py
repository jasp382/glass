"""
Manage DBMS Tables
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


def create_tbl(db: str, tbl: dict | list[dict], api: str = 'psql') -> dict | list[dict]:
    """
    Create tables (with constraints and indexes) in a PostgreSQL or SQLite
    database.

    Parameters
    ----------
    db : str
        Database name or SQLite file.
    tbl : dict or list of dict
        Table definitions with keys ``TABLE``, ``COLUMNS`` and optionally
        ``CONSTRAINTS`` and ``IDXS``::

            {'TABLE': 'pxclasses',
             'COLUMNS': ['pxid INT', 'clsid INT', 'garea numeric'],
             'CONSTRAINTS': ['PRIMARY KEY (pxid, clsid)'],
             'IDXS': {'px_idx': 'btree (pxid)'}}
    api : str, default 'psql'
        ``'psql'`` or ``'sqlite'``.

    Returns
    -------
    dict or list of dict
        ``tbl``.
    """

    from glass.pys import obj_to_lst

    _tbl = obj_to_lst(tbl)

    qs = []
    for t in _tbl:
        tname = t["TABLE"]
        cols  = ", ".join(t["COLUMNS"])

        if "CONSTRAINTS" not in t:
            cts = ""
        else:
            t["CONSTRAINTS"] = obj_to_lst(t["CONSTRAINTS"])

            cts = f", {', '.join(t['CONSTRAINTS'])}"

        qs.append(f"CREATE TABLE {tname} ({cols}{cts})")

        if "IDXS" in t:
            for k in t["IDXS"]:
                qs.append((
                    f"CREATE INDEX {k} ON {t['TABLE']} "
                    f"USING {t['IDXS'][k]}"
                ))
    
    if api == 'psql':
        from glass.sql.c import sqlcon
    
        con = sqlcon(db)
    
    elif api == 'sqlite':
        import sqlite3
        
        con = sqlite3.connect(db)
    
    cursor = con.cursor()

    for q in qs:
        cursor.execute(q)

    con.commit()

    cursor.close()
    con.close()
    
    return tbl


def new_view(sqliteDb: str, newView: str, q: str) -> str:
    """
    Create a view in a SQLite database.

    Parameters
    ----------
    sqliteDb : str
        Database file.
    newView : str
        View name.
    q : str
        ``SELECT`` query.

    Returns
    -------
    str
        ``newView``.
    """

    import sqlite3
    
    conn = sqlite3.connect(sqliteDb)
    cs = conn.cursor()
    
    cs.execute(f"CREATE VIEW {newView} AS {q}")
    
    conn.commit()
    cs.close()
    conn.close()
    
    return newView


def rename_tbl(db: str, tblNames: dict[str, str]) -> str | list[str]:
    """
    Rename PostgreSQL tables.

    Parameters
    ----------
    db : str
        Database.
    tblNames : dict of {str: str}
        Old name -> new name.

    Returns
    -------
    str or list of str
        New name(s).
    """
    
    from glass.sql.c import sqlcon
    
    con = sqlcon(db)
    
    cursor = con.cursor()
    
    new_names =[]
    for k in tblNames:
        cursor.execute(
            f"ALTER TABLE {k} RENAME TO {tblNames[k]}"
        )
        new_names.append(tblNames[k])
    
    con.commit()
    
    cursor.close()
    con.close()
    
    return new_names[0] if len(new_names) == 1 else new_names


"""
Delete Tables
"""

def del_tables(db: str, pg_table_s: str | list[str], isViews: bool | None = None,
               isBasename: bool | None = None, db_set: str = 'default') -> None:
    """
    Drop PostgreSQL tables or views (in batches of 100).

    Parameters
    ----------
    db : str
        Database.
    pg_table_s : str or list of str
        Names, or name parts with ``isBasename``.
    isViews : bool, optional
        Drop views instead of tables.
    isBasename : bool, optional
        Drop every table/view whose name contains one of ``pg_table_s``.
    db_set : str, default 'default'
        Connection profile.
    """
    
    from glass.pys   import obj_to_lst
    from glass.sql.c import sqlcon
    
    pg_table_s = obj_to_lst(pg_table_s)
    
    if isBasename:
        if not isViews:
            from glass.prop.sql import lst_tbl
        
            pg_table_s = lst_tbl(db, api='psql', basename=pg_table_s, db_set=db_set)
        else:
            from glass.prop.sql import lst_views
            
            pg_table_s = lst_views(db, basename=pg_table_s, dbset=db_set)
        
    con = sqlcon(db, dbset=db_set)
    
    l = []
    for i in range(0, len(pg_table_s), 100):
        l.append(pg_table_s[i:i+100])
    
    tref = 'TABLE' if not isViews else 'VIEW'
    ts   = ', '.join(lt)
    for lt in l:
        cursor = con.cursor()
        cursor.execute(f'DROP {tref} IF EXISTS {ts};')
        con.commit()
        cursor.close()
    
    con.close()


def drop_tbldata(db: str, table: str, where: str | None = None, dbset: str = 'default') -> None:
    """
    Delete rows of a PostgreSQL table.

    Parameters
    ----------
    db : str
        Database.
    table : str
        Table.
    where : str, optional
        SQL condition; all rows if omitted.
    dbset : str, default 'default'
        Connection profile.
    """
    
    from glass.sql.c import sqlcon
    
    con = sqlcon(db, dbset=dbset)
    
    cursor = con.cursor()  

    whr = "" if not where else f" WHERE {where}"
    
    cursor.execute(f"DELETE FROM {table}{whr};")
    
    con.commit()
    cursor.close()
    con.close()


def drop_where_cols_are_same(db: str, table: str, colA: str, colB: str) -> None:
    """
    Delete the rows where two columns have the same value.

    Parameters
    ----------
    db : str
        Database.
    table : str
        Table.
    colA : str
        First column.
    colB : str
        Second column.
    """
    
    from glass.sql.c import sqlcon
    
    con = sqlcon(db)
    
    cursor = con.cursor()
    
    cursor.execute(f'DELETE FROM {table} WHERE {colA}={colB}')
    
    con.commit()
    cursor.close()
    con.close()

"""
Write new tables or edit tables in Database
"""


def update_table(db: str, pg_table: str, dic_new_values: dict[str, str],
                 dic_ref_values: dict[str, str] | None = None, logic_operator: str = 'OR') -> None:
    """
    Update values of a PostgreSQL table. Values are SQL expressions, so text
    must be quoted: ``{"name": "'Coimbra'"}``.

    Parameters
    ----------
    db : str
        Database.
    pg_table : str
        Table.
    dic_new_values : dict of {str: str}
        Column -> new value (SQL).
    dic_ref_values : dict of {str: str}, optional
        Conditions column -> value; ``'NULL'`` means ``IS NULL``. All rows if
        omitted.
    logic_operator : str, default 'OR'
        How conditions are combined: ``'OR'`` or ``'AND'``.

    Raises
    ------
    ValueError
        If ``logic_operator`` is not valid.
    """
    
    from glass.sql.c import sqlcon

    __logic_operator = ' OR ' if logic_operator == 'OR' else ' AND ' \
        if logic_operator == 'AND' else None

    if not __logic_operator:
        raise ValueError((
            'Defined operator is not valid.\n '
            'The valid options are \'OR\' and \'AND\'')
        )

    con = sqlcon(db)

    cursor = con.cursor()
    
    if dic_ref_values:
        whrLst = []
        for x in dic_ref_values:
            if dic_ref_values[x] == 'NULL':
                whrLst.append(f'{x} IS NULL')
            else:
                whrLst.append(f'{x}={dic_ref_values[x]}')
        
        whr = f" WHERE {__logic_operator.join(whrLst)}"
    
    else:
        whr = ""

    update_query = "UPDATE {tbl} SET {pair_new}{where};".format(
        tbl=pg_table,
        pair_new=",".join(["{fld}={v}".format(
            fld=x, v=dic_new_values[x]) for x in dic_new_values]),
        where = whr
    )

    cursor.execute(update_query)

    con.commit()
    cursor.close()
    con.close()


def update_query(db: str, table: str, new_values: dict[str, str], wherePairs: dict[str, str], whrLogic: str = 'OR') -> None:
    """
    Update values of a SQLite table (values are SQL expressions).

    Parameters
    ----------
    db : str
        Database file.
    table : str
        Table.
    new_values : dict of {str: str}
        Column -> new value.
    wherePairs : dict of {str: str}
        Conditions column -> value.
    whrLogic : str, default 'OR'
        ``'OR'`` or ``'AND'``.

    Raises
    ------
    ValueError
        If ``whrLogic`` is not valid.
    """
    
    import sqlite3
    
    conn = sqlite3.connect(db)
    cs   = conn.cursor()
    
    LOGIC_OPERATOR = " OR " if whrLogic == "OR" else " AND " \
        if whrLogic == "AND" else None
    
    if not LOGIC_OPERATOR:
        raise ValueError("whrLogic value is not valid")
    
    Q = "UPDATE {} SET {} WHERE {}".format(
        table, ", ".join(["{}={}".format(
            k, new_values[k]) for k in new_values
        ]),
        LOGIC_OPERATOR.join(["{}={}".format(
            k, wherePairs[k]) for k in wherePairs
        ])
    )
    
    cs.execute(Q)
    
    conn.commit()
    cs.close()
    conn.close()
    

def set_values_use_pndref(sqliteDB: str, table: str, colToUpdate: str, pndDf: pd.DataFrame,
                          valCol: str, whrCol: str, newCol: bool | None = None) -> None:
    """
    Update a SQLite column using a DataFrame of value/condition pairs: for each
    value of ``valCol``, rows matching the conditions in ``whrCol`` (joined with
    OR) get that value.

    Parameters
    ----------
    sqliteDB : str
        Database file.
    table : str
        Table.
    colToUpdate : str
        Column to update.
    pndDf : pandas.DataFrame
        Rules.
    valCol : str
        Column of ``pndDf`` with the values.
    whrCol : str
        Column of ``pndDf`` with SQL conditions.
    newCol : bool, optional
        Create ``colToUpdate`` (integer) first.
    """
    
    import sqlite3
    
    conn = sqlite3.connect(sqliteDB)
    cs   = conn.cursor()
    
    if newCol:
        cs.execute("ALTER TABLE {} ADD COLUMN {} integer".format(
            table, colToUpdate
        ))
    
    VALUES = pndDf[valCol].unique()
    
    for val in VALUES:
        filterDf = pndDf[pndDf[valCol] == val]
        
        cs.execute("UPDATE {} SET {}={} WHERE {}".format(
            table, colToUpdate, val,
            str(filterDf[whrCol].str.cat(sep=" OR "))
        ))
    
    conn.commit()
    cs.close()
    conn.close()


def replace_null_with_other_col_value(db: str, pgtable: str, nullFld: str, replaceFld: str) -> None:
    """
    Fill NULL values of a column with the value of another column of the same
    row.

    Parameters
    ----------
    db : str
        Database.
    pgtable : str
        Table.
    nullFld : str
        Column with NULLs.
    replaceFld : str
        Column with replacement values.
    """
    
    from glass.sql.c import sqlcon
    
    con = sqlcon(db)
    
    cursor = con.cursor()
    
    cursor.execute(
        "UPDATE {t} SET {nullF}=COALESCE({repF}) WHERE {nullF} IS NULL".format(
            t=pgtable, nullF=nullFld, repF=replaceFld
        )
    )
    
    con.commit()
    cursor.close()
    con.close()


def distinct_to_table(db: str, pgtable: str, outable: str, cols: str | list[str] | None = None) -> str:
    """
    Create a table with the distinct rows of a table (``GROUP BY`` all selected
    columns).

    Parameters
    ----------
    db : str
        Database.
    pgtable : str
        Input table.
    outable : str
        Output table.
    cols : str or list of str, optional
        Columns (all if omitted).

    Returns
    -------
    str
        ``outable``.
    """
    
    from glass.pys   import obj_to_lst
    from glass.sql.c import sqlcon
    
    cols = obj_to_lst(cols)
    
    if not cols:
        from glass.prop.sql import cols_name
        
        cols = cols_name(db, pgtable, api='psql')
    
    con = sqlcon(db)
    
    cs = con.cursor()
    
    cs.execute((
        "CREATE TABLE {nt} AS "
        "SELECT {cls} FROM {t} GROUP BY {cls}"
    ).format(nt=outable, cls=', '.join(cols), t=pgtable
    ))
    
    con.commit()
    cs.close()
    con.close()
    
    return outable


"""
Merge Tables
"""

def tbls_to_tbl(db: str, lst_tables: list[str], outTable: str) -> str:
    """
    Append tables with the same columns into a new table (``UNION ALL``).

    Parameters
    ----------
    db : str
        Database.
    lst_tables : list of str
        Tables.
    outTable : str
        Output table.

    Returns
    -------
    str
        ``outTable``.
    """

    from glass.sql.q import q_to_ntbl
    
    sql = " UNION ALL ".join([
        f"SELECT * FROM {t}" for t in lst_tables])
    
    outTable = q_to_ntbl(db, outTable, sql, api='psql')
    
    return outTable
