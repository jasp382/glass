"""
Information about SQL databases and tables (PostgreSQL, SQLite, MySQL):
databases, tables, views, row counts, columns and their types.
"""

from __future__ import annotations

from glass.sql.c import sqlcon

"""
Info about databases
"""

def lst_db(dbset: str | None = None) -> list[str]:
    """
    List the databases of a PostgreSQL server.

    Parameters
    ----------
    dbset : str, optional
        Connection profile in ``glass/cons/con-postgresql.json``
        (``'default'`` if omitted).

    Returns
    -------
    list of str
        Database names.
    """
    
    con = sqlcon(None, dbset='default' if not dbset else dbset)
    
    cursor = con.cursor()
    
    cursor.execute("SELECT datname FROM pg_database")
    
    return [d[0] for d in cursor.fetchall()]


def db_exists(db: str, dbset: str = 'default') -> int:
    """
    Check whether a PostgreSQL database exists.

    Parameters
    ----------
    db : str
        Database name.
    dbset : str, default 'default'
        Connection profile in ``glass/cons/con-postgresql.json``.

    Returns
    -------
    int
        ``1`` if it exists, ``0`` otherwise.
    """

    con = sqlcon(None, dbset=dbset)
        
    cursor = con.cursor()
    
    cursor.execute("SELECT datname FROM pg_database")
    
    dbs = [d[0] for d in cursor.fetchall()]
    
    con.close()
    
    return 1 if db in dbs else 0


"""
Tables Info
"""

def lst_views(db: str, schema: str = 'public', basename: str | list[str] | None = None,
              dbset: str = 'default') -> list[str]:
    """
    List the views of a PostgreSQL schema.

    Parameters
    ----------
    db : str
        Database name.
    schema : str, default 'public'
        Schema.
    basename : str or list of str, optional
        Keep only views whose name contains one of these strings.
    dbset : str, default 'default'
        Connection profile in ``glass/cons/con-postgresql.json``.

    Returns
    -------
    list of str
        View names.
    """
    
    from glass.pys      import obj_to_lst
    from glass.sql.q import q_to_obj
    
    basename = obj_to_lst(basename)
    
    bnamestr = "" if not basename else " AND (" + " OR ".join([
        f"table_name LIKE '%%{b}%%'" for b in basename]) + ")"
    
    views = q_to_obj(db, (
        "SELECT table_name FROM information_schema.views "
        f"WHERE table_schema='{schema}'{bnamestr}"
    ), dbset=dbset)
    
    return views.table_name.tolist()


def lst_tbl(db: str, schema: str = 'public', excludeViews: bool | None = None,
            api: str = 'psql', basename: str | list[str] | None = None,
            db_set: str = 'default') -> list[str]:
    """
    List the tables of a database.

    Parameters
    ----------
    db : str
        Database name (PostgreSQL/MySQL) or file (SQLite).
    schema : str, default 'public'
        Schema (PostgreSQL).
    excludeViews : bool, optional
        PostgreSQL only: leave views out.
    api : str, default 'psql'
        ``'psql'``, ``'sqlite'`` or ``'mysql'``.
    basename : str or list of str, optional
        Keep only tables whose name contains one of these strings.
    db_set : str, default 'default'
        Connection profile in ``glass/cons/con-postgresql.json``.

    Returns
    -------
    list of str
        Table names.

    Raises
    ------
    ValueError
        If ``api`` is not supported.
    """
    
    from glass.pys import obj_to_lst
    
    basename = obj_to_lst(basename)
    
    bnamestr = "" if not basename else " AND (" + " OR ".join([
        f"table_name LIKE '%%{b}%%'" for b in basename]) + ")"
    
    if api == 'psql':
        from glass.sql.q import q_to_obj
        
        Q = (
            "SELECT table_name FROM information_schema.tables "
            f"WHERE table_schema='{schema}'{bnamestr}"
        )
    
        tbls = q_to_obj(db, Q, db_api='psql', dbset=db_set)
    
        if excludeViews:
            views = lst_views(db, schema=schema, dbset=db_set)
        
            __tbls = [i for i in tbls.table_name.tolist() if i not in views]
    
        else:
            __tbls = tbls.table_name.tolist()
    
    elif api == 'sqlite':
        """
        List tables in one sqliteDB
        """
        
        import sqlite3
        
        conn = sqlite3.connect(db)
        cursor = conn.cursor()
        
        tables = cursor.execute((
            "SELECT name FROM sqlite_master "
            f"WHERE type='table'{bnamestr.replace('table_name', 'name')}"
        ))
        
        __tbls = [n[0] for n in tables]
        
        cursor.close()
        conn.close()
    
    elif api == 'mysql':
        """
        List Tables in MySQL Database
        """
        
        from glass.sql.c import alchemy_engine
        
        c = alchemy_engine(db, api='mysql')
        
        __tbls = c.table_names()
    
    else:
        raise ValueError(f'API {api} is not available!')
    
    return __tbls


"""
Counting in table
"""

def row_num(db: str, table: str, where: str | None = None, api: str = 'psql',
            dbset: str = 'default') -> int:
    """
    Count the rows of a table or query.

    Parameters
    ----------
    db : str
        Database name (PostgreSQL) or file (SQLite).
    table : str
        Table name, or a query starting with ``'SELECT '``.
    where : str, optional
        SQL condition without the ``WHERE`` keyword.
    api : str, default 'psql'
        ``'psql'`` or ``'sqlite'``.
    dbset : str, default 'default'
        Connection profile in ``glass/cons/con-postgresql.json``.

    Returns
    -------
    int
        Number of rows.
    """
    
    from glass.sql.q import q_to_obj

    whr = "" if not where else f" WHERE {where}"
    
    if not table.startswith('SELECT '):
        Q = f"SELECT COUNT(*) AS nrows FROM {table}{whr}"
    else:
        Q = f"SELECT COUNT(*) AS nrows FROM ({table}) AS foo{whr}"
    
    d = q_to_obj(db, Q, db_api=api, dbset=dbset)
    
    return int(d.iloc[0].nrows)


"""
Info about fields in table
"""

def cols_name(dbname: str, table: str, sanitizeSpecialWords: bool = True, api: str = 'psql',
              dbset: str = 'default') -> list[str]:
    """
    List the column names of a table or query.

    Parameters
    ----------
    dbname : str
        Database name (PostgreSQL/MySQL) or file (SQLite).
    table : str
        Table name, or (PostgreSQL) a query starting with ``'SELECT '``.
    sanitizeSpecialWords : bool, default True
        PostgreSQL only: wrap reserved words (``glass.cons.psql.PG_SPECIAL_WORDS``)
        in double quotes.
    api : str, default 'psql'
        ``'psql'``, ``'sqlite'`` or ``'mysql'``.
    dbset : str, default 'default'
        Connection profile in ``glass/cons/con-postgresql.json``.

    Returns
    -------
    list of str
        Column names (a NumPy array with ``'mysql'``).

    Raises
    ------
    ValueError
        If ``api`` is not supported.
    """
    
    if api == 'psql':
        c = sqlcon(dbname, sqlAPI='psql', dbset=dbset)

        tbl_d = table if not table.startswith('SELECT ') \
            else f"({table}) AS fooo"
    
        cursor = c.cursor()
        cursor.execute(f"SELECT * FROM {tbl_d} LIMIT 1;")
        colnames = [desc[0] for desc in cursor.description]
    
        if sanitizeSpecialWords:
            from glass.cons.psql import PG_SPECIAL_WORDS
    
            for i in range(len(colnames)):
                if colnames[i] in PG_SPECIAL_WORDS:
                    colnames[i] = f'"{colnames[i]}"'
    
    elif api == 'sqlite':
        import sqlite3
        
        con = sqlite3.connect(dbname)
        
        cursor = con.execute(f"SELECT * FROM {table} LIMIT 1")
        
        colnames = list(map(lambda x: x[0], cursor.description))
    
    elif api == 'mysql':
        from glass.sql.q import q_to_obj
        
        data = q_to_obj(
            dbname, f"SELECT * FROM {table} LIMIT 1", db_api='mysql')
        
        colnames = data.columns.values
    
    else:
        raise ValueError(f'API {api} is not available')
    
    return colnames


def cols_type(dbname: str, table: str, sanitizeColName: bool = True,
              pyType: bool = True) -> dict[str, type | str]:
    """
    Return the column names and types of a PostgreSQL table.

    Parameters
    ----------
    dbname : str
        Database name.
    table : str
        Table name.
    sanitizeColName : bool, default True
        Wrap reserved words in double quotes.
    pyType : bool, default True
        If True, map PostgreSQL types to Python types
        (:func:`glass.cons.psql.map_psqltypes`); otherwise return type names.

    Returns
    -------
    dict
        Column name -> type.
    """
    
    from glass.cons.psql import PG_SPECIAL_WORDS, map_psqltypes
    
    c = sqlcon(dbname)
    
    cursor = c.cursor()
    cursor.execute(f"SELECT * FROM {table} LIMIT 1;")
    coltypes = {
        desc[0]: map_psqltypes(
            desc[1], python=pyType) for desc in cursor.description
    }
    
    if sanitizeColName:
        coltypes = {
            (f'"{name}"' if name in PG_SPECIAL_WORDS else name): t
            for name, t in coltypes.items()
        }
    
    return coltypes


def cols_type2(db: str, tbl: str) -> dict[str, str]:
    """
    Return the PostgreSQL type of each column of a table, from
    ``information_schema.columns``.

    Parameters
    ----------
    db : str
        Database name.
    tbl : str
        Table name.

    Returns
    -------
    dict of {str: str}
        Column name -> ``udt_name`` (e.g. ``'int4'``, ``'varchar'``,
        ``'geometry'``), in column order.
    """

    c = sqlcon(db)

    cursor = c.cursor()

    sql = """
    SELECT column_name, udt_name 
    FROM information_schema.columns
    WHERE table_name = %s
    ORDER BY ordinal_position;
    """

    cursor.execute(sql, (tbl,))
    cols = cursor.fetchall()

    return {t[0] : t[1] for t in cols}


"""
Table Meta
"""

def check_last_id(db: str, pk: str, table: str) -> int:
    """
    Return the highest value of a key column.

    Parameters
    ----------
    db : str
        PostgreSQL database name.
    pk : str
        Key column.
    table : str
        Table name.

    Returns
    -------
    int
        Maximum value, or 0 if the table is empty.
    """
    
    from glass.sql.q import q_to_obj
    
    q = f"SELECT MAX({pk}) AS fid FROM {table}"
    d = q_to_obj(db, q, db_api='psql').fid.tolist()
    
    if not d[0]:
        return 0
    else:
        return d[0]

