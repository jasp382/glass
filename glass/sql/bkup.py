"""
Dump Databases and their tables
"""

from __future__ import annotations

from glass.pys import execmd
from glass.cons.psql import con_psql


def dump_db(db: str, outSQL: str, api: str = 'psql') -> str:
    """
    Dump a database to a plain SQL script.

    Parameters
    ----------
    db : str
        Database.
    outSQL : str
        Output SQL file.
    api : str, default 'psql'
        ``'psql'`` (``pg_dump``) or ``'mysql'`` (``mysqldump``).

    Returns
    -------
    str
        ``outSQL``.

    Raises
    ------
    ValueError
        If ``api`` is not available.
    """
    
    if api == 'psql':
        

        condb = con_psql()

        cmd = (
            f"pg_dump -U {condb['USER']} -h {condb['HOST']} "
            f"-p {condb['PORT']} -w {db} > {outSQL}"
        )
    
    elif api == 'mysql':
        from glass.cons.mysql import con_mysql

        condb = con_mysql()

        cmd = (
            f"mysqldump -u {condb['USER']} --port {condb['PORT']} "
            f"-p{condb['PASSWORD']} --host {condb['HOST']} "
            f"{db} > {outSQL}"
        )
    
    else:
        raise ValueError(f'{api} API is not available')
    
    outcmd = execmd(cmd)
    
    return outSQL


def dump_tbls(db: str, tables: str | list[str], outsql: str, startWith: bool | None = None) -> str:
    """
    Dump PostgreSQL tables to a custom-format file (``pg_dump -Fc``).

    Parameters
    ----------
    db : str
        Database.
    tables : str or list of str
        Tables, or name prefixes with ``startWith``.
    outsql : str
        Output file.
    startWith : bool, optional
        If True, dump every table whose name starts with one of ``tables``.

    Returns
    -------
    str
        ``outsql``.
    """
    
    from glass.pys import obj_to_lst
    
    tbls = obj_to_lst(tables)
    
    if startWith:
        from glass.prop.sql import lst_tbl
        
        db_tbls = lst_tbl(db, api='psql')
        
        dtbls = []
        for t in db_tbls:
            for b in tbls:
                if t.startswith(b):
                    dtbls.append(t)
        
        tbls = dtbls
    
    condb = con_psql()

    user, host, port = condb["USER"], host=condb["HOST"], condb["PORT"]
    tbl = " ".join([f"-t {t}" for t in tbls])
    
    outcmd = execmd((
        f"pg_dump -Fc -U {user} -h {host} -p {port} "
        f"-w {tbl} {db} > {outsql}"
    ))
    
    return outsql

