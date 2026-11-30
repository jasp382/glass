"""
Tools for DBMS and SQL
"""

from __future__ import annotations


def psql_cmd(db_name: str, sqlfile: str, dbcon: str | None = None) -> str:
    """
    Run SQL scripts in a PostgreSQL database with ``psql``.

    Parameters
    ----------
    db_name : str
        Database.
    sqlfile : str
        SQL script, or a folder whose ``.sql`` files are all run.
    dbcon : str, optional
        Connection profile in ``glass/cons/con-postgresql.json``.

    Returns
    -------
    str
        ``db_name``.
    """
    
    import os
    from glass.pys       import execmd
    from glass.cons.psql import con_psql

    cdb = con_psql(db_set=dbcon)

    if os.path.isdir(sqlfile):
        from glass.pys.oss import lst_ff

        sqls = lst_ff(sqlfile, file_format='.sql')
    else:
        sqls = [sqlfile]
    
    cmd = (
        f"psql -h {cdb['HOST']} -U {cdb['USER']} "
        f"-p {cdb['PORT']} -w {db_name} < "
    )
    
    for s in sqls:
        outcmd = execmd(f"{cmd}{s}")
    
    return db_name

