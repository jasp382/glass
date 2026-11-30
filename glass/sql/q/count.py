"""
Execute queries to extract data from a PGSQL Database
"""

from __future__ import annotations

from glass.sql.q import q_to_obj
from glass.wt    import obj_to_tbl


def count_by_periods_with_certain_duration(db: str, PERIOD_INTERVAL: str, pgtable: str, TIME_FIELD: str,
                                           outTable: str, filterWhere: str | None = None) -> str:
    """
    Count the rows of a table in consecutive periods of the day and write the
    counts to a table file.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    PERIOD_INTERVAL : str
        Period length as ``'hh:mm:ss'``, e.g. ``'01:00:00'``.
    pgtable : str
        Table.
    TIME_FIELD : str
        Text column with the time (``'HH24:MI:SS'``).
    outTable : str
        Output table file (one row per period).
    filterWhere : str, optional
        SQL condition applied to all counts.

    Returns
    -------
    str
        ``outTable``.
    """
    
    import pandas
    from glass.pys.tm import day_to_intervals2
    
    # Get Intervals
    INTERVALS = day_to_intervals2(PERIOD_INTERVAL)
    
    # For each interval/period, count the number of rows
    counting = None
    for _int_ in INTERVALS:
        QUERY = (
            "SELECT COUNT(*) AS count FROM {table} WHERE "
            "TO_TIMESTAMP({timeCol}, 'HH24:MI:SS') >= "
            "TO_TIMESTAMP('{minLower}', 'HH24:MI:SS') AND "
            "TO_TIMESTAMP({timeCol}, 'HH24:MI:SS') < "
            "TO_TIMESTAMP('{minUpper}', 'HH24:MI:SS'){whr}"
        ).format(
            table    =  pgtable, timeCol  = TIME_FIELD,
            minLower = _int_[0], minUpper =   _int_[1],
            whr      = "" if not filterWhere else " AND ({})".format(
                filterWhere
            )
        )
        
        count = q_to_obj(db, QUERY, db_api='psql')
        
        count.rename(index={0 : "{}-{}".format(
            _int_[0][:5], _int_[1][:5]
        )}, inplace=True)
        
        if type(counting) != pandas.DataFrame:
            counting = count.copy()
        
        else:
            counting = counting.append(count, ignore_index=False)
    
    obj_to_tbl(counting, outTable)
    
    return outTable


def count_entity_periods_with_certain_duration(db: str, PERIOD_INTERVAL: str, PGTABLE: str, TIME_FIELD: str,
                                               ENTITY_FIELD: str, OUT_TABLE: str,
                                               filterWhere: str | None = None) -> str:
    """
    Count the rows of each entity in consecutive periods of the day (one column
    per period) and write them to a table file.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    PERIOD_INTERVAL : str
        Period length as ``'hh:mm:ss'``.
    PGTABLE : str
        Table.
    TIME_FIELD : str
        Text column with the time (``'HH24:MI:SS'``).
    ENTITY_FIELD : str
        Entity column.
    OUT_TABLE : str
        Output table file.
    filterWhere : str, optional
        SQL condition.

    Returns
    -------
    str
        ``OUT_TABLE``.
    """
    
    from glass.pys.tm      import day_to_intervals2
    from glass.pd.joins import combine_dfs
    from glass.wt       import obj_to_tbl
    
    # Get Intervals
    INTERVALS = day_to_intervals2(PERIOD_INTERVAL)
    
    # For each interval/period, count the number of rows by entity
    counting = []
    for _int in INTERVALS:
        Q = (
            "SELECT {entityCol}, COUNT({entityCol}) AS {cntCol} "
            "FROM {table} WHERE "
            "TO_TIMESTAMP({timeCol}, 'HH24:MI:SS') >= "
            "TO_TIMESTAMP('{minLower}', 'HH24:MI:SS') AND "
            "TO_TIMESTAMP({timeCol}, 'HH24:MI:SS') < "
            "TO_TIMESTAMP('{minUpper}', 'HH24:MI:SS'){whr} "
            "GROUP BY {entityCol}"
        ).format(
            cntCol = "s{}_e{}".format(_int[0][:5], _int[1][:5]).replace(":", "_"),
            table  = PGTABLE, timeCol=TIME_FIELD, entityCol=ENTITY_FIELD,
            minLower=_int[0], minUpper=_int[1],
            whr = "" if not filterWhere else " AND ({}) ".format(filterWhere)
        )
        
        count = q_to_obj(db, Q, db_api='psql')
        
        counting.append(count)
    
    mainDf = combine_dfs(counting[0], counting[1:], ENTITY_FIELD)
    
    obj_to_tbl(mainDf, OUT_TABLE)
    
    return OUT_TABLE


def count_by_groupcols_and_periods(db: str, pgtable: str, COLUMNS_TO_GROUP: list[str], HOUR_FIELD: str,
                                   MINUTES_FIELD: str, COUNT_FIELD_NAME: str, OUTPUT_FILE: str,
                                   PERIOD_INTERVAL: int | None = None,
                                   PERIODS: list | None = None) -> None:
    """
    Count rows by groups of columns in periods of the day defined by hour and
    minute columns, and write the counts to a table file.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    pgtable : str
        Table.
    COLUMNS_TO_GROUP : list of str
        Grouping columns.
    HOUR_FIELD : str
        Hour column (also receives the period label in the output).
    MINUTES_FIELD : str
        Minute column.
    COUNT_FIELD_NAME : str
        Name of the count column.
    OUTPUT_FILE : str
        Output table file.
    PERIOD_INTERVAL : int, optional
        Period length in minutes (see :func:`glass.pys.tm.day_to_intervals`).
    PERIODS : list, optional
        Explicit periods ``[((h0, m0), (h1, m1)), ...]``; take precedence.

    Raises
    ------
    ValueError
        If neither ``PERIODS`` nor ``PERIOD_INTERVAL`` is given.
    """
    
    from glass.pys.tm import day_to_intervals
    from glass.wt  import obj_to_tbl
    
    if not PERIODS and not PERIOD_INTERVAL:
        raise ValueError((
            "Please give value to PERIODS or PERIODS_INTERAL. "
            "If PERIODS and PERIODS_INTERVAL, PERIODS will have priority."
        ))
    
    INTERVALS = day_to_intervals(PERIOD_INTERVAL) if not PERIODS else PERIODS
    
    i = 0
    for interval in INTERVALS:
        start, end = interval
        
        INTERVAL_STR = '{}h{}-{}h{}'.format(start[0], start[1], end[0], end[1])
        
        if start[0] == end[0]:
            QUERY = (
                "SELECT {cols}, COUNT({col}) AS {countname} FROM {table} "
                "WHERE {hourF}={hour} AND "
                "{minF} >= {minLower} AND {minF} < {minUpper} "
                "GROUP BY {cols}"
            ).format(
                table=pgtable, cols=', '.join(COLUMNS_TO_GROUP),
                col=COLUMNS_TO_GROUP[0], countname=COUNT_FIELD_NAME,
                hourF=HOUR_FIELD, hour=str(start[0]),
                minF=MINUTES_FIELD, minLower=str(start[1]), minUpper=str(end[1])
            )
        
        else:
            if end[0] - start[0] == 1:
                QUERY = (
                    "SELECT {cols}, COUNT({col}) AS {countname} FROM {table} "
                    "WHERE ({hourF}={hourLower} AND {minF}>={minLower}) OR "
                    "({hourF}={hourUpper} AND {minF} < {minUpper}) "
                    "GROUP BY {cols}"
                ).format(
                    table=pgtable, cols=', '.join(COLUMNS_TO_GROUP),
                    col=COLUMNS_TO_GROUP[0], countname=COUNT_FIELD_NAME,
                    hourF=HOUR_FIELD, hourLower=str(start[0]), hourUpper=str(end[0]),
                    minF=MINUTES_FIELD, minLower=str(start[1]), minUpper=str(end[1])
                )
            
            else:
                mHours = [start[0] + i for i in range(1, end[0] - start[0])]
                
                QUERY = (
                    "SELECT {cols}, COUNT({col}) AS {countname} FROM {table} "
                    "WHERE ({hourF}={hourLower} AND {minF}>={minLower}) OR "
                    "{mean_hours_exp} OR "
                    "({hourF}={hourUpper} AND {minF} < {minUpper}) "
                    "GROUP BY {cols}"
                ).format(
                    table=pgtable, cols=', '.join(COLUMNS_TO_GROUP),
                    col=COLUMNS_TO_GROUP[0], countname=COUNT_FIELD_NAME,
                    hourF=HOUR_FIELD, hourLower=str(start[0]), hourUpper=str(end[0]),
                    minF=MINUTES_FIELD, minLower=str(end[1]), minUpper=str(end[1]),
                    mean_hours_exp=" OR ".join([
                        "({}={} AND {} >= 0)".format(
                            HOUR_FIELD, h, MINUTES_FIELD
                        ) for h in mHours
                    ])
                )
        
        countTbl = q_to_obj(db, QUERY, db_api='psql')
        
        countTbl[HOUR_FIELD] = INTERVAL_STR
        
        if not i:
            table = countTbl
            i+=1
        else:
            table = table.append(countTbl, ignore_index=True)
    
    obj_to_tbl(table, OUTPUT_FILE)


def sel_where_groupByIs(db: str, table: str, groupByCols: str | list[str], grpByOp: str, grpByVal: int | float,
                        outTable: str, filterWhere: str | None = None) -> str:
    """
    Create a table with the rows whose group (by some columns) has a count that
    meets a condition, e.g. rows of groups with more than one row.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    table : str
        Table.
    groupByCols : str or list of str
        Grouping columns.
    grpByOp : str
        Comparison operator, e.g. ``'>'``.
    grpByVal : int or float
        Value compared with the group count.
    outTable : str
        Output table.
    filterWhere : str, optional
        Extra SQL condition.

    Returns
    -------
    str
        ``outTable``.

    Examples
    --------
    With ``groupByCols=['day', 'hour']``, ``grpByOp='>'`` and ``grpByVal=1`` the
    output has the rows of every day/hour with more than one row.
    """
    
    from glass.pys   import obj_to_lst
    from glass.sql.q import q_to_ntbl
    
    groupByCols = obj_to_lst(groupByCols)
    
    q = (
        "SELECT {t}.* FROM {t} INNER JOIN ("
            "SELECT {cls}, COUNT({col}) AS cnt_{col} "
            "FROM {t} GROUP BY {cls}"
        ") AS foo ON {jOn} "
        "WHERE foo.cnt_{col} {op} {val}{fwhr}"
    ).format(
        t=table, cls=", ".join(groupByCols),
        col=groupByCols[0],
        jOn=" AND ".join(["{t}.{c} = foo.{c}".format(
            t=table, c=x) for x in groupByCols]),
        op=grpByOp, val=grpByVal,
        fwhr="" if not filterWhere else " AND ({})".format(filterWhere)
    )
    
    outTable = q_to_ntbl(db, outTable, q, api='psql')
    
    return outTable

def count_rows_by_entity_and_shpJoin(dbn: str, PG_TABLE: str, PG_ENTITY: str, PG_PIVOT_COL: str,
                                     SHP_TABLE: str, SHP_ENTITY: str, RESULT_SHP: str,
                                     WHERE: str | None = None) -> str:
    """
    Count rows by entity and by the values of a pivot column (one column per
    value) and join the counts to a vector file.

    Parameters
    ----------
    dbn : str
        PostgreSQL database.
    PG_TABLE : str
        Table.
    PG_ENTITY : str
        Entity column.
    PG_PIVOT_COL : str
        Column whose values become columns.
    SHP_TABLE : str
        Vector file with the entities.
    SHP_ENTITY : str
        Entity column of the vector file.
    RESULT_SHP : str
        Output vector file.
    WHERE : str, optional
        SQL condition.

    Returns
    -------
    str
        ``RESULT_SHP``.
    """
    
    from glass.rd       import tbl_to_obj
    from glass.sql.q    import q_to_obj
    from glass.pd       import series_to_list
    from glass.wt.shp    import df_to_shp
    from glass.pd.joins import combine_dfs
    from glass.sql.q    import q_to_ntbl
    from glass.sql.tbl  import del_tables
    
    
    # Get GROUP BYed data
    # Get row counting using GROUPBY with ENTITY AND PIVOT_COL
    q = ("SELECT {entity}, {pivc}, COUNT({entity}) AS n{entity} "
         "FROM {tbl} {whr}GROUP BY {entity}, {pivc}").format(
        entity=PG_ENTITY, tbl=PG_TABLE, pivc=PG_PIVOT_COL,
        whr="" if not WHERE else "WHERE {} ".format(WHERE)
    )
    
    selData = q_to_ntbl(dbn, "seldata", q, api='psql')
    
    # Get columns of the output table
    pivotCols = q_to_obj(dbn,
        "SELECT {piv} FROM {tb} GROUP BY {piv}".format(
            tb=selData, piv=PG_PIVOT_COL
        ), db_api='psql'
    )
    pivotCols = series_to_list(pivotCols[PG_PIVOT_COL])
    
    # Get data for each new column - new column data in one dataframe
    pre_pivot = [q_to_obj(dbn,
        "SELECT {entity}, n{entity} FROM {t} WHERE {c}='{pivcol}'".format(
            entity=PG_ENTITY, t=selData, c=PG_PIVOT_COL, pivcol=col
        ), db_api='psql'
    ) for col in pivotCols]
    
    # In pre_pivot DF, give the correct name to the n{entity} column
    for i in range(len(pre_pivot)):
        pre_pivot[i].rename(columns={
            "n{}".format(PG_ENTITY) : pivotCols[i]
        }, inplace=True)
    
    # Join all dataframes into one
    pivot_df = pre_pivot[0]
    pivot_df = combine_dfs(pivot_df, pre_pivot[1:], PG_ENTITY)
    
    # Join pivot_df to the Given ESRI Shapefile
    shpDf = tbl_to_obj(SHP_TABLE)
    
    shpDf = shpDf.merge(pivot_df, how='outer',
                        left_on=SHP_ENTITY, right_on=PG_ENTITY)
    
    df_to_shp(shpDf, RESULT_SHP)
    
    del_tables(dbn, selData)
    
    return RESULT_SHP

