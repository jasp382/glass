"""
Join Operations
"""

from __future__ import annotations


def join_to_get_aggattr(db: str, a: str, b: str, pk: str, fk: str, attr: str, otbl: str) -> str:
    """
    Add to table A the sum of an attribute of the related rows of table B (left
    join).

    Parameters
    ----------
    db : str
        Database.
    a : str
        Main table.
    b : str
        Related table.
    pk : str
        Key column of A.
    fk : str
        Column of B referencing A.
    attr : str
        Column of B to sum.
    otbl : str
        Output table.

    Returns
    -------
    str
        ``otbl``.
    """

    from glass.sql.q import q_to_ntbl

    q = (
        f"SELECT mtbl.*, jtbl.{attr} "
        f"FROM {a} AS mtbl "
        "LEFT JOIN ("
            f"SELECT {fk}, SUM({attr}) AS {attr} "
            f"FROM {b} GROUP BY {fk}"
        ") AS jtbl "
        f"ON mtbl.{pk} = jtbl.{fk}"
    )

    nt = q_to_ntbl(db, otbl, q, api='psql')

    return otbl

