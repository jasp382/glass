"""
Connect to Databases
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

    from sqlalchemy.engine import Engine



def sqlcon(db: str | None, sqlAPI: str = 'psql', dbset: str = 'default') -> Any:
    """
    Open a connection to a PostgreSQL or MySQL database.

    Parameters
    ----------
    db : str or None
        Database name. With PostgreSQL and None, connects to the server in
        autocommit mode (to create or drop databases).
    sqlAPI : str, default 'psql'
        ``'psql'`` (psycopg2) or ``'mysql'`` (mysql-connector).
    dbset : str, default 'default'
        Connection profile in ``glass/cons/con-postgresql.json``.

    Returns
    -------
    psycopg2.extensions.connection or mysql.connector.MySQLConnection
        Open connection; close it after use.

    Raises
    ------
    ValueError
        If the connection fails or ``sqlAPI`` is not available.
    """
    
    if sqlAPI == 'psql':
        import psycopg2
        from glass.cons.psql import con_psql

        conparam = con_psql(db_set=dbset)
    
        try:
            if not db:
                from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
                c = psycopg2.connect(
                    user=conparam["USER"], password=conparam["PASSWORD"],
                    host=conparam["HOST"], port=conparam["PORT"]
                )
                c.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    
            else:
                c = psycopg2.connect(
                    database=db, user=conparam["USER"],
                    password=conparam["PASSWORD"], host=conparam["HOST"],
                    port=conparam["PORT"],
                )
        
            return c
    
        except psycopg2.Error as e:
            raise ValueError(str(e))
    
    elif sqlAPI == 'mysql':
        import mysql.connector
        from glass.cons.mysql import con_mysql

        conparam = con_mysql()
        
        c = mysql.connector.connect(
            user=conparam["USER"], password=conparam["PASSWORD"],
            host=conparam["HOST"], database=db,
            port=conparam["PORT"]
        )
        
        return c
    
    else:
        raise ValueError(f"{sqlAPI} API is not available")


def alchemy_engine(db: str, api: str = 'psql', dbset: str = 'default') -> Engine:
    """
    Create a SQLAlchemy engine (used by pandas to read and write tables).

    Parameters
    ----------
    db : str
        Database name (PostgreSQL/MySQL) or file (SQLite).
    api : str, default 'psql'
        ``'psql'``, ``'sqlite'`` or ``'mysql'``.
    dbset : str, default 'default'
        PostgreSQL connection profile.

    Returns
    -------
    sqlalchemy.engine.Engine
        Engine.

    Raises
    ------
    ValueError
        If ``api`` is not available.
    """
    
    from sqlalchemy import create_engine
    
    if api == 'psql':
        """
        Get engine that could be used for pandas to import data into
        PostgreSQL
        """

        from glass.cons.psql import con_psql

        conparam = con_psql(db_set=dbset)
    
        return create_engine(
            'postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}'.format(
                user=conparam["USER"], password=conparam["PASSWORD"],
                host=conparam["HOST"], port=conparam["PORT"],
                db=db
            )
        )
    
    elif api == 'sqlite':
        """
        Return Alchemy Engine for SQLITE
        """
        
        from glass.pys.oss import os_name
        
        if os_name() == 'Windows':
            constr = rf'sqlite:///{db}'
        else:
            constr = f'sqlite:///{db}'
    
        return create_engine(constr)
    
    elif api == 'mysql':
        """
        Return MySQL Engine
        """

        from glass.cons.mysql import con_mysql

        conparam = con_mysql()
        
        return create_engine('mysql://{usr}:{pw}@{host}/{db}'.format(
            usr=conparam['USER'], pw=conparam["PASSWORD"],
            host=conparam['HOST'], db=db
        ))
    
    else:
        raise ValueError(f'API {api} is not available!')

