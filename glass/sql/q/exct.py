"""
Extract data from DATABASE
"""

from __future__ import annotations


def distinct_val(db: str, pgtable: str, column: str | list[str]) -> list[dict]:
    """
    Return the distinct values (or combinations) of columns.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    pgtable : str
        Table.
    column : str or list of str
        Column(s).

    Returns
    -------
    list of dict
        One record per distinct combination.
    """
    
    from glass.pys      import obj_to_lst
    from glass.sql.q import q_to_obj
    
    data = q_to_obj(db,
        "SELECT {col} FROM {t} GROUP BY {col};".format(
            col=", ".join(obj_to_lst(column)), t=pgtable
        ), db_api='psql'
    ).to_dict(orient="records")
    
    return data


def run_query_for_values_in_col(db: str, query: str, table_interest_col: str, interest_col: str,
                                outworkspace: str) -> None:
    """
    Run a query once for each distinct value of a column and write each result
    to ``<table>_<value>.xlsx``.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    query : str
        Query with a ``{}`` placeholder for the value (quoted automatically for
        text columns).
    table_interest_col : str
        Table with the column.
    interest_col : str
        Column whose values are iterated.
    outworkspace : str
        Output folder.
    """
    
    import os
    from glass.sql.q    import q_to_obj
    from glass.prop.sql import cols_type
    from glass.wt       import obj_to_tbl
    
    fields_types = cols_type(db, table_interest_col)
    
    # Get  unique values
    VALUES = q_to_obj(db,
        "SELECT {col} FROM {t} GROUP BY {col}".format(
            col=interest_col, t=table_interest_col
        ), db_api='psql'
    )[interest_col].tolist()
    
    # Aplly query for every value in VALUES
    # Write data in excel
    for value in VALUES:
        data = q_to_obj(db, query.format(
            str(value[0]) if fields_types[interest_col] != str else \
            "'{}'".format(str(value[0]))
        ), db_api='psql')
        
        obj_to_tbl(data, os.path.join(outworkspace, '{}_{}.xlsx'.format(
            table_interest_col, str(value[0])
        )))


def rows_notin_q(db: str, tblA: str, tblB: str, joinCols: dict[str, str], newTable: str,
                 cols_to_mantain: str | list[str] | None = None, tblAisQuery: str | None = None,
                 tblBisQuery: str | None = None) -> str:
    """
    Create a table with the rows of A that have no match in B (anti join).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    tblA : str
        Table A.
    tblB : str
        Table B.
    joinCols : dict of {str: str}
        Column of A -> column of B.
    newTable : str
        Output table.
    cols_to_mantain : str or list of str, optional
        Columns to keep (all of A if omitted).
    tblAisQuery : str, optional
        Query used as table A (aliased ``tblA``).
    tblBisQuery : str, optional
        Query used as table B (aliased ``tblB``).

    Returns
    -------
    str
        ``newTable``.
    """
    
    from glass.pys   import obj_to_lst
    from glass.sql.q import q_to_ntbl
    
    cols_to_mantain = obj_to_lst(cols_to_mantain)
    
    q = (
        "SELECT {cls} FROM {ta} LEFT JOIN {tb} ON "
        "{rel} WHERE {tblB}.{fldB} IS NULL"
    ).format(
        cls=cols_to_mantain if cols_to_mantain else "{}.*".format(tblA),
        ta=tblA if not tblAisQuery else tblAisQuery,
        tb=tblB if not tblBisQuery else tblBisQuery,
        rel=" AND ".join(["{ta}.{ca} = {tb}.{cb}".format(
            ta=tblA, tb=tblB, ca=k, cb=joinCols[k]
        ) for k in joinCols])
    )
    
    newTable = q_to_ntbl(db, newTable, q, api='psql')
    
    return newTable
