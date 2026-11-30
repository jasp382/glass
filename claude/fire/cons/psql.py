"""
Constants for PostgreSQL Operations
"""

from __future__ import annotations


PG_SPECIAL_WORDS = ['table', 'column', 'natural', 'group', 'left', 'right',
                    'order']

def con_psql(db_set: str | None = 'default') -> dict:
    """
    PostgreSQL connection parameters read from ``con-postgresql.json``.

    Parameters
    ----------
    db_set : str, default 'default'
        Name of the connection set.

    Returns
    -------
    dict
        Connection parameters.
    """

    import json, os

    con_param = json.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'con-postgresql.json'
    ), 'r'))

    db_set = 'default' if db_set == None or \
        db_set not in con_param else db_set

    return con_param[db_set]
