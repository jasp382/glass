"""
Django database management
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.db.models import Model


def get_next_pk(modelcls: type[Model], pkcol: str | None = None) -> int:
    """
    Next value of the primary-key sequence of a model (PostgreSQL).

    Parameters
    ----------
    modelcls : type
        Model class.
    pkcol : str, optional
        Primary-key column (``'id'``).

    Returns
    -------
    int
        Next value.
    """

    from django.db import connection

    pkcol = 'id' if not pkcol else pkcol

    c = connection.cursor()

    tname = modelcls._meta.db_table

    c.execute(f"SELECT nextval('{tname}_{pkcol}_seq')")
    
    row = c.fetchone()

    return row[0]
