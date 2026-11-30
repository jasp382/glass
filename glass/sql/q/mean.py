"""
Get Means
"""

from __future__ import annotations


def meandays_by_entity(db: str, pgtable: str, DAY_FIELD: str, ENTITY_FIELD: str, COUNT_FIELD_NAME: str,
                       OUTPUT_FILE: str, EXCLUDE_DAYS: list[str] | None = None) -> str:
    """
    Mean number of rows per day for each entity (counts computed day by day with
    pandas).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    pgtable : str
        Table.
    DAY_FIELD : str
        Day column (text).
    ENTITY_FIELD : str
        Entity column.
    COUNT_FIELD_NAME : str
        Name of the mean column.
    OUTPUT_FILE : str
        Output table file.
    EXCLUDE_DAYS : list of str, optional
        Days to ignore.

    Returns
    -------
    str
        ``OUTPUT_FILE``.
    """
    
    from glass.sql.q import q_to_obj
    from glass.wt    import obj_to_tbl
    
    # Get days
    VALUES = q_to_obj(db, 
        "SELECT {col} FROM {t} GROUP BY {col}".format(
            col=DAY_FIELD, t=pgtable
        ), db_api='psql'
    )[DAY_FIELD].tolist()
    
    # For every day, Group rows by entities
    tableArray = []
    for day in VALUES:
        if EXCLUDE_DAYS:
            if day[0] in EXCLUDE_DAYS:
                continue
        
        QUERY = (
            "SELECT {col}, COUNT({col}) AS {countname} FROM {table} "
            "WHERE {dayF}='{d}' GROUP BY {col}"
        ).format(
            col=ENTITY_FIELD, countname=COUNT_FIELD_NAME,
            table=pgtable, dayF=DAY_FIELD, d=day[0]
        )
        
        countTbl = q_to_obj(db, QUERY, db_api='psql')
        
        tableArray.append(countTbl)
    
    # Get mean for all entities
    main_table = tableArray[0]
    TMP_COUNT_FIELD_NAME = 'join_' + COUNT_FIELD_NAME
    TMP_JOIN_FIELD = 'id_entity'
    
    for i in range(1, len(tableArray)):
        tableArray[i].rename(columns={
            COUNT_FIELD_NAME: TMP_COUNT_FIELD_NAME,
            ENTITY_FIELD: TMP_JOIN_FIELD}, inplace=True)
        
        main_table = main_table.merge(
            tableArray[i], how='outer', left_on=ENTITY_FIELD,
            right_on=TMP_JOIN_FIELD
        )
        
        main_table.fillna(0, inplace=True)
        main_table[ENTITY_FIELD].replace(
            0, main_table[TMP_JOIN_FIELD], inplace=True)
        
        main_table[COUNT_FIELD_NAME] = main_table[COUNT_FIELD_NAME] + \
            main_table[TMP_COUNT_FIELD_NAME]
        main_table.drop([
            TMP_COUNT_FIELD_NAME, TMP_JOIN_FIELD], axis=1, inplace=True)
    
    main_table[COUNT_FIELD_NAME] = main_table[COUNT_FIELD_NAME] / len(tableArray)
    
    obj_to_tbl(main_table, OUTPUT_FILE)

    return OUTPUT_FILE


def meanrowsday_by_entity(psqldb: str, pgtable: str, dayField: str, entityField: str | list[str], out_file: str,
                          filterData: str | None = None, newMeanField: str | None = None,
                          numberDays: int | None = None) -> str:
    """
    Mean number of rows per day for each entity, computed in one SQL query.

    Parameters
    ----------
    psqldb : str
        PostgreSQL database.
    pgtable : str
        Table.
    dayField : str
        Day column.
    entityField : str or list of str
        Entity column(s).
    out_file : str
        Output table file.
    filterData : str, optional
        SQL condition.
    newMeanField : str, optional
        Name of the mean column (``'mean_rows'``).
    numberDays : int, optional
        Number of days to divide by; by default, the number of days present in
        the data.

    Returns
    -------
    str
        ``out_file``.
    """
    
    from glass.pys      import obj_to_lst
    from glass.sql.q import q_to_obj
    from glass.wt    import obj_to_tbl
    
    entityField = obj_to_lst(entityField)
    mean_field  = "mean_rows" if not newMeanField else newMeanField
    
    ndaysQ = "SELECT {} AS nday".format(numberDays) if numberDays else \
        ("SELECT MAX(nday) AS nday FROM ("
            "SELECT row_number() OVER(ORDER BY {dayF}) AS nday "
            "FROM {t} {whr}"
            "GROUP BY {dayF}"
        ") AS fooday").format(
            whr="" if not filterData else "WHERE {} ".format(filterData),
            dayF=dayField, t=pgtable
        )
    
    # Get mean rows of all days by entity
    q = (
        "SELECT {entityF}, (SUM(conta) / nday) AS {mF} "
        "FROM ("
            "SELECT {entityF}, {dayF}, COUNT({cnt}) AS conta "
            "FROM {t} {whr}"
            "GROUP BY {entityF}, {dayF}"
        ") AS foo, ({getD}) AS foo2 "
        "GROUP BY {entityF}, nday"
    ).format(
        entityF=", ".join(entityField),
        dayF=dayField, mF=mean_field,
        cnt=entityField[0], t=pgtable,
        whr="" if not filterData else "WHERE {} ".format(filterData),
        getD=ndaysQ
    )
    
    data = q_to_obj(psqldb, q, db_api='psql')
    
    obj_to_tbl(data, out_file)
    
    return out_file


def meanrowsday_of_periods_by_entity(psql_con: str, pgtable: str, dayField: str, hourField: str,
                                     minutesField: str, secondField: str, entityField: str | list[str],
                                     PERIODS: list[tuple[str, str]], outFile: str,
                                     filterData: str | None = None, numberDays: int | None = None) -> str:
    """
    Mean number of rows per day for each entity and period of the day, computed
    in SQL.

    Parameters
    ----------
    psql_con : str
        PostgreSQL database.
    pgtable : str
        Table.
    dayField : str
        Day column.
    hourField : str
        Hour column.
    minutesField : str
        Minute column.
    secondField : str
        Second column.
    entityField : str or list of str
        Entity column(s).
    PERIODS : list of tuple of (str, str)
        Periods ``[('07:30:00', '09:30:00'), ...]``.
    outFile : str
        Output table file.
    filterData : str, optional
        SQL condition.
    numberDays : int, optional
        Number of days to divide by.

    Returns
    -------
    str
        ``outFile``.
    """
    
    from glass.pys      import obj_to_lst
    from glass.sql.q import q_to_obj
    from glass.wt    import obj_to_tbl
    
    def get_case(PTUPLE, PFIELD):
        return (
            "CASE "
                "WHEN TO_TIMESTAMP("
                    "COALESCE(CAST({h} AS text), '') || ':' || "
                    "COALESCE(CAST({m} AS text), '') || ':' || "
                    "COALESCE(CAST({s} AS text), ''), 'HH24:MI:SS'"
                ") >= TO_TIMESTAMP('{tLower}', 'HH24:MI:SS') AND "
                "TO_TIMESTAMP("
                    "COALESCE(CAST({h} AS text), '') || ':' || "
                    "COALESCE(CAST({m} AS text), '') || ':' || "
                    "COALESCE(CAST({s} AS text), ''), 'HH24:MI:SS'"
                ") < TO_TIMESTAMP('{tUpper}', 'HH24:MI:SS') "
                "THEN 1 ELSE 0 "
            "END AS {fld}"
        ).format(
            h=hourField, m=minutesField, s=secondField,
            tLower=PTUPLE[0], tUpper=PTUPLE[1],
            fld=PFIELD
        )
    
    entityField = obj_to_lst(entityField)
    
    periodsCols = [
        "p{ha}h{ma}_{hb}h{mb}".format(
            ha=p[0].split(':')[0], ma=p[0].split(':')[1],
            hb=p[1].split(':')[0], mb=p[1].split(':')[1]
        ) for p in PERIODS
    ]
    
    ndaysQ = "SELECT {} AS nday".format(numberDays) if numberDays else \
        ("SELECT MAX(nday) AS nday FROM ("
            "SELECT row_number() OVER(ORDER BY {dayF}) AS nday "
            "FROM {t} {whr}"
            "GROUP BY {dayF}"
        ") AS dayt")
    
    # Get mean rows of all days by entity and period
    q = (
        "SELECT {entityF}, {meanSq}, nday FROM ("
            "SELECT {entityF}, {dayF}, {sumSeq} FROM ("
                "SELECT {entityF}, {dayF}, {caseSt} FROM {t} {whr}"
            ") AS foo "
            "WHERE {whrSq} "
            "GROUP BY {entityF}, {dayF}"
        ") AS foo2, ({getND}) AS fooday "
        "GROUP BY {entityF}, nday"
    ).format(
        entityF = ", ".join(entityField),
        meanSq  = ", ".join([
            "(SUM({f}) / nday) AS {f}".format(f=p) for p in periodsCols
        ]),
        dayF    = dayField,
        sumSeq  = ", ".join([
            "SUM({f}) AS {f}".format(f=p) for p in periodsCols
        ]),
        caseSt=", ".join([
            get_case(PERIODS[x], periodsCols[x]) for x in range(len(PERIODS))
        ]),
        t=pgtable,
        whr="" if not filterData else "WHERE {} ".format(filterData),
        whrSq=" OR ".join(["{}=1".format(p) for p in periodsCols]),
        getND=ndaysQ
    )
    
    data = q_to_obj(psql_con, q, db_api='psql')
    
    obj_to_tbl(data, outFile)
    
    return outFile


def matrix_od_mean_dist_by_group(MATRIX_OD: str, ORIGIN_COL: str, GROUP_ORIGIN_ID: str,
                                 GROUP_ORIGIN_NAME: str, GROUP_DESTINA_ID: str,
                                 GROUP_DESTINA_NAME: str, TIME_COL: str, epsg: int, db: str,
                                 RESULT_MATRIX: str) -> str:
    """
    Mean travel time between groups of origins and destinations from an OD
    matrix (origins first averaged per origin entity).

    Parameters
    ----------
    MATRIX_OD : str
        Vector file with the OD matrix (origin, origin group, destination group,
        time).
    ORIGIN_COL : str
        Origin entity column.
    GROUP_ORIGIN_ID : str
        Origin group id column.
    GROUP_ORIGIN_NAME : str
        Origin group name column.
    GROUP_DESTINA_ID : str
        Destination group id column.
    GROUP_DESTINA_NAME : str
        Destination group name column.
    TIME_COL : str
        Time (or distance) column.
    epsg : int
        EPSG code of the matrix.
    db : str
        Not used: a database named after the matrix file is created.
    RESULT_MATRIX : str
        Output Excel file (sheet ``matrix``).

    Returns
    -------
    str
        ``RESULT_MATRIX``.
    """
    
    from glass.pys.oss   import fprop
    from glass.it.db  import shp_to_psql
    from glass.sql.db import create_pgdb
    from glass.sql.q  import q_to_ntbl
    from glass.it     import db_to_tbl
    
    db = create_pgdb(fprop(MATRIX_OD, 'fn'), overwrite=True)
    
    TABLE = shp_to_psql(
        db, MATRIX_OD, pgTable=f"tbl_{db}",
        api="pandas", srs=epsg
    )
    
    OUT_TABLE = q_to_ntbl(db, fprop(RESULT_MATRIX, 'fn'), (
        f"SELECT {GROUP_ORIGIN_ID}, {GROUP_ORIGIN_NAME}, {GROUP_DESTINA_ID}, "
        f"{GROUP_DESTINA_NAME}, AVG(mean_time) AS mean_time FROM ("
            f"SELECT {ORIGIN_COL}, {GROUP_ORIGIN_ID}, {GROUP_ORIGIN_NAME}, "
            f"{GROUP_DESTINA_ID}, {GROUP_DESTINA_NAME}, "
            f"AVG({TIME_COL}) AS mean_time FROM {TABLE} "
            f"GROUP BY {ORIGIN_COL}, {GROUP_ORIGIN_ID}, {GROUP_ORIGIN_NAME}, "
            f"{GROUP_DESTINA_ID}, {GROUP_DESTINA_NAME}"
        ") AS foo "
        f"GROUP BY {GROUP_ORIGIN_ID}, {GROUP_ORIGIN_NAME}, "
        f"{GROUP_DESTINA_ID}, {GROUP_DESTINA_NAME} "
        f"ORDER BY {GROUP_ORIGIN_ID}, {GROUP_DESTINA_ID}"
    ), api='psql')
    
    return db_to_tbl(
        db, f"SELECT * FROM {OUT_TABLE}", RESULT_MATRIX,
        sheetsNames="matrix", dbAPI='psql'
    )

