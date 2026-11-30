"""
Tools to manage Table Keys
"""

from __future__ import annotations


from glass.sql.c import sqlcon


def create_pk(db: str, tbl: str, new_col: str) -> None:
    """
    Add a ``BIGSERIAL`` primary key column to a PostgreSQL table.

    Parameters
    ----------
    db : str
        Database.
    tbl : str
        Table.
    new_col : str
        New column.
    """
    conn = sqlcon(db)
    
    cs = conn.cursor()
    cs.execute((
        f"ALTER TABLE {tbl} ADD COLUMN {new_col} "
        "BIGSERIAL PRIMARY KEY;"
    ))

    conn.commit()
    cs.close()
    conn.close()


def multiCols_FK_to_singleCol(db: str, tbl_wPk: str, pkCol: str, tbl_multiFk: str,
                              fkCols: dict[str, str], newTable: str,
                              colsSel: str | list[str] | None = None,
                              whrCls: str | None = None) -> str:
    """
    Replace a multi-column foreign key by a single-column one: rows of a table
    are joined to the table whose primary key they reference through several
    columns.

    Parameters
    ----------
    db : str
        Database.
    tbl_wPk : str
        Table with the primary key.
    pkCol : str
        Primary key column.
    tbl_multiFk : str
        Table referencing ``tbl_wPk`` through several columns.
    fkCols : dict of {str: str}
        Column of ``tbl_wPk`` -> matching column of ``tbl_multiFk``.
    newTable : str
        Output table: ``pkCol`` plus the columns of ``tbl_multiFk`` (or
        ``colsSel``).
    colsSel : str or list of str, optional
        Columns of ``tbl_wPk`` to select instead of all columns of
        ``tbl_multiFk``.
    whrCls : str, optional
        SQL condition (without ``WHERE``).

    Returns
    -------
    str
        Output table.

    Raises
    ------
    ValueError
        If ``fkCols`` is not a dict.

    Examples
    --------
    Main table ``PK | col_1 | col_2`` with rows ``1 | 0 | 0`` and ``2 | 1 | 1``;
    a row ``1 | 1`` in ``tbl_multiFk`` gets ``FK = 2``.
    """
    
    if type(fkCols) != dict:
        raise ValueError(
            "fkCols parameter should be a dict"
        )
    
    from glass.pys   import obj_to_lst
    from glass.sql.q import q_to_ntbl
    
    colsSel = obj_to_lst(colsSel)

    cols = f"{tbl_multiFk}.*" if not colsSel else \
        ", ".join([f"{tbl_wPk}.{c}" for c in colsSel])
    
    whr="" if not whrCls else f" WHERE {whrCls}"

    onrel = " AND ".join([(
        f"{tbl_multiFk}.{fkCols[k]} = "
        f"{tbl_wPk}.{k}"
    ) for k in fkCols])
    
    q = (
        f"SELECT {tbl_wPk}.{pkCol}, {cols} "
        f"FROM {tbl_multiFk} "
        f"INNER JOIN {tbl_wPk} "
        f"ON {onrel}{whr}"
    )
    
    outbl = q_to_ntbl(db, newTable, q, api='psql')
    
    return outbl

