"""
Analyse time references in PGTABLES
"""

from __future__ import annotations


def ID_rows_with_temporal_proximity_by_entities(db: str, table: str, entity_field: str | list[str],
                                                day_field: str, hour_field: str, hour_decimal_field: str,
                                                time_tolerance: float, outXlsPath: str) -> str:
    """
    Flag, for each entity, day and hour with more than one row, whether two rows
    are closer in time than a tolerance. Slow for large tables.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    table : str
        Table with entity, day, hour and decimal hour columns.
    entity_field : str or list of str
        Entity column(s).
    day_field : str
        Day column.
    hour_field : str
        Hour column.
    hour_decimal_field : str
        Time as decimal hours (e.g. 5.10).
    time_tolerance : float
        Tolerance in minutes.
    outXlsPath : str
        Output table: groups with a ``time_difference`` column (1 if rows are
        closer than the tolerance).

    Returns
    -------
    str
        ``outXlsPath``.
    """
    
    from glass.pys         import obj_to_lst
    from glass.sql.q    import q_to_obj
    from glass.prop.sql import cols_type
    from glass.wt       import obj_to_tbl
    
    entity_field = obj_to_lst(entity_field)
    COLS = entity_field + [day_field, hour_field]
    COLS_TYPE = cols_type(db, table)
    
    # TIME TOLERANCE IN HOURS
    TIME_TOLERANCE = time_tolerance / 60.0
    
    def thereIsRowsSameTimeInt(row):
        whr = []
        for c in COLS:
            if COLS_TYPE[c] == str:
                whr.append("{}='{}'".format(c, row[c]))
            else:
                whr.append("{}={}".format(c, row[c]))
        
        hourRows = q_to_obj(db,
            "SELECT {} FROM {} WHERE {}".format(
                hour_decimal_field, table,
                " AND ".join(whr)
            ), db_api='psql'
        )[hour_decimal_field].tolist()
        
        for i in range(len(hourRows)):
            for e in range(i+1, len(hourRows)):
                dif = abs(hourRows[i][0] - hourRows[e][0])
                
                if dif < TIME_TOLERANCE:
                    break
            
            if dif < TIME_TOLERANCE:
                break
        
        if dif < TIME_TOLERANCE:
            row['time_difference'] = 1
        else:
            row['time_difference'] = 0
        
        return row
    
    # Count entity occourrences for one day and hour
    countsByEntityTime = q_to_obj(db, (
        "SELECT {scols}, conta FROM "
        "(SELECT {scols}, COUNT({ent}) AS conta FROM {tbl} "
        "GROUP BY {scols}) AS foo WHERE conta > 1"
    ).format(
        scols = ', '.join(COLS), ent = entity_field[0],
        tbl = table
    ), db_api='psql')
    
    # For each row in the last count, When count is > 1
    # Check time difference between rows for one day and hour
    countsByEntityTime = countsByEntityTime.apply(
        lambda x: thereIsRowsSameTimeInt(x), axis=1
    )
    
    obj_to_tbl(countsByEntityTime, outXlsPath)
    
    return outXlsPath


def del_rows_by_temporal_proximity(db: str, table: str, entity_fields: str | list[str], day_field: str,
                                   hour_field: str, hour_decimal: str, minute_field: str,
                                   second_field: str, time_tolerance: float, outresult: str,
                                   exclusionRows: str | None = None) -> str:
    """
    Create a table without the rows that follow the previous row of the same
    entity and day within a time tolerance (window function ``LAG``).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    table : str
        Input table.
    entity_fields : str or list of str
        Entity column(s).
    day_field : str
        Day column.
    hour_field : str
        Hour column.
    hour_decimal : str
        Time as decimal hours.
    minute_field : str
        Minute column.
    second_field : str
        Second column.
    time_tolerance : float
        Tolerance in minutes.
    outresult : str
        Output table with the rows kept and a ``deltatime`` column.
    exclusionRows : str, optional
        Table to store the rows removed.

    Returns
    -------
    str
        ``outresult``.

    Raises
    ------
    ValueError
        If ``entity_fields`` is empty.
    """
    
    from glass.pys   import obj_to_lst
    from glass.sql.q import q_to_ntbl
    
    entity_fields = obj_to_lst(entity_fields)
    
    if not entity_fields:
        raise ValueError("entity_fields value is not valid!")
    
    if exclusionRows:
        # Get Rows deleted in table
        
        sql = (
            "SELECT *, ({hourDec} - previous_hour) AS deltatime FROM ("
                "SELECT *, {lag_entity}, "
                "LAG({hourDec}) OVER(PARTITION BY "
                    "{entityCols}, {dayF} ORDER BY "
                    "{entityCols}, {dayF}, {hourF}, {minutesF}, {secondsF}"
                ") AS previous_hour "
                "FROM {mtable} ORDER BY {entityCols}, {dayF}, "
                "{hourF}, {minutesF}, {secondsF}"
            ") AS w_previous_tbl "
            "WHERE previous_hour IS NOT NULL AND "
            "({hourDec} - previous_hour) < {tol} / 60.0"
        ).format(
            hourDec=hour_decimal,
            lag_entity = ", ".join([
                "LAG({cl}) OVER(PARTITION BY {ent}, {d} ORDER BY {ent}, {d}, {h}, {m}, {s}) AS prev_{cl}".format(
                    cl=c, ent=", ".join(entity_fields),
                    d=day_field, h=hour_field, m=minute_field, s=second_field
                ) for c in entity_fields]),
            entityCols=", ".join(entity_fields), dayF=day_field,
            hourF=hour_field, minutesF=minute_field, secondsF=second_field,
            mtable=table, tol=str(time_tolerance)
        )
        
        q_to_ntbl(db, exclusionRows, sql, api='psql')
    
    # Get rows outside the given time tolerance
    sql = (
        "SELECT *, ({hourDec} - previous_hour) AS deltatime FROM ("
            "SELECT *, {lag_entity}, "
            "LAG({hourDec}) OVER(PARTITION BY {entityCols}, {dayF} ORDER BY "
            "{entityCols}, {dayF}, {hourF}, {minutesF}, "
            "{secondsF}) AS previous_hour "
            "FROM {mtable} ORDER BY {entityCols}, {dayF}, {hourF}, "
            "{minutesF}, {secondsF}"
        ") AS w_previous_tbl "
        "WHERE ({hourDec} - previous_hour) IS NULL OR "
        "({hourDec} - previous_hour) > {tol} / 60.0"
    ).format(
        hourDec=hour_decimal,
        lag_entity=", ".join([
            "LAG({cl}) OVER(PARTITION BY {ent}, {d} ORDER BY {ent}, {d}, {h}, {m}, {s}) AS prev_{cl}".format(
                cl=c, ent=", ".join(entity_fields), d=day_field,
                h=hour_field, m=minute_field, s=second_field
        ) for c in entity_fields]),
        entityCols=", ".join(entity_fields), dayF=day_field, hourF=hour_field,
        minutesF=minute_field, secondsF=second_field,
        mtable=table, tol=str(time_tolerance)
    )
    
    q_to_ntbl(db, outresult, sql, api='psql')
    
    return outresult

