"""
Use duplicates in tables
"""

from __future__ import annotations


def show_duplicates_in_xls(db_name: str, table: str, pkCols: str | list[str], outFile: str, tableIsQuery: bool | None = None) -> str:
    """
    Write the rows whose key columns are repeated to a table file.

    Parameters
    ----------
    db_name : str
        PostgreSQL database.
    table : str
        Table, or a query with ``tableIsQuery``.
    pkCols : str or list of str
        Columns that should be unique.
    outFile : str
        Output table file.
    tableIsQuery : bool, optional
        If True, ``table`` is a ``SELECT`` query.

    Returns
    -------
    str
        ``outFile``.

    Raises
    ------
    ValueError
        If ``pkCols`` is empty.
    """
    
    from glass.pys   import obj_to_lst
    from glass.sql.q import q_to_obj
    from glass.wt    import obj_to_tbl
    
    pkCols = obj_to_lst(pkCols)
    
    if not pkCols:
        raise ValueError("pkCols value is not valid")
    
    if not tableIsQuery:
        q = (
            "SELECT {t}.* FROM {t} INNER JOIN ("
                "SELECT {cls}, COUNT({cnt}) AS conta FROM {t} "
                "GROUP BY {cls}"
            ") AS foo ON {rel} "
            "WHERE conta > 1"
        ).format(
            t=table, cls=", ".join(pkCols), cnt=pkCols[0],
            rel=" AND ".join([
                "{t}.{c} = foo.{c}".format(t=table, c=col) for col in pkCols
            ])
        )
    
    else:
        q = (
            "SELECT foo.* FROM ({q_}) AS foo INNER JOIN ("
                "SELECT {cls}, COUNT({cnt}) AS conta "
                "FROM ({q_}) AS foo2 GROUP BY {cls}"
            ") AS jt ON {rel} "
            "WHERE conta > 1" 
        ).format(
            q_=table, cls=", ".join(pkCols), cnt=pkCols[0],
            rel=" AND ".join([
                "foo.{c} = jt.{c}".format(c=x) for x in pkCols
            ])
        )
    
    data = q_to_obj(db_name, q, db_api='psql')
    
    obj_to_tbl(data, outFile)
    
    return outFile

