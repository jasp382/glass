"""
Time distance tools
"""

from __future__ import annotations


def cumulated_timedist_bet_stops(db: str, STOPS_BY_ROUTE_TABLE: dict, STOP_TIMES_TABLE: dict, OUT_TABLE: str) -> str:
    """
    Cumulated travel time between every pair of stops of each route, from the
    times between consecutive stops.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    STOPS_BY_ROUTE_TABLE : dict
        Stops table: ``NAME``, ``ID``, ``STOP``, ``ORDER``, ``CIRC``,
        ``ISCIRC``.
    STOP_TIMES_TABLE : dict
        Excel with consecutive-stop times: ``FILE``, ``ROUTE``, ``ORIGIN``,
        ``DESTIN``, ``TIME_F``.
    OUT_TABLE : str
        Output table.

    Returns
    -------
    str
        ``OUT_TABLE``.
    """
    
    import pandas
    from glass.tbl.xls.fm  import xlstimedelta_to_pddf
    from glass.sql.q   import q_to_obj, q_to_ntbl
    from glass.sql.c   import alchemy_engine
    from glass.sql.tbl import tbls_to_tbl
    from glass.sql.tbl import del_tables
    
    def get_stops_by_route(isCIRC):
        stp_by_route = q_to_obj(db, (
            "SELECT {t}.{routeF} AS fid_route, {t}.{stopF} AS stop_a, "
            "{t}.{orderF} AS order_a, "
            "aux.{stopF} AS stop_b, aux.{orderF} AS order_b "
            "FROM {t} INNER JOIN {t} AS aux "
            "ON {t}.{routeF} = aux.{routeF} "
            "WHERE {t}.{circfield}{operator}{circvalue} "
            "ORDER BY {t}.{routeF}, {t}.{orderF}, aux.{orderF}"
        ).format(
            routeF    = STOPS_BY_ROUTE_TABLE["ID"],
            stopF     = STOPS_BY_ROUTE_TABLE["STOP"],
            orderF    = STOPS_BY_ROUTE_TABLE["ORDER"],
            t         = STOPS_BY_ROUTE_TABLE["NAME"],
            circfield = STOPS_BY_ROUTE_TABLE["CIRC"],
            circvalue = STOPS_BY_ROUTE_TABLE["ISCIRC"],
            operator  = "=" if isCIRC else "<>"
        ))
        
        return stp_by_route
    
    # Get time for each ordered pair of stops in a route
    # (not all possible pairs/trips)
    time_by_routes = xlstimedelta_to_pddf(
        STOP_TIMES_TABLE["FILE"], STOP_TIMES_TABLE["TIME_F"],
        columnsToMantain=[
            STOP_TIMES_TABLE["ROUTE"], STOP_TIMES_TABLE["ORIGIN"],
            STOP_TIMES_TABLE["DESTIN"], STOP_TIMES_TABLE["TIME_F"]
        ]
    )
    
    def assign_duration_to_trips(table):
        """
        Assign time travel between origin and destination
        in a new column of the table object
        """
        
        # Create auxiliar table for self join
        aux_join = table.copy()
        
        # Rename cols of aux_join
        aux_join.rename(columns={
            "fid_route" : "fid_aux", "stop_a": "aux_a", "stop_b": "aux_b",
            "order_a" : "aux_o_a", "order_b" : "aux_o_b"
        }, inplace=True)
        
        # Execute Join
        joined = table.merge(aux_join, how='inner',
                             left_on="fid_route", right_on="fid_aux")
        
        joined.drop("fid_aux", axis=1, inplace=True)
        
        joined = joined[
            (joined["order_b"] >= joined["aux_o_b"]) & \
            (joined["order_a"] <= joined["aux_o_a"]) & \
            (joined["aux_o_b"] - joined["aux_o_a"] == 1)
        ]
        
        # aaa is route
        #joined["aaa"] = joined["fid_route"].str[:3]
        joined["aaa"] = joined.fid_route
        
        table_with_duration = joined.merge(
            time_by_routes, how='inner',
            left_on=["aaa", "aux_a", "aux_b"],
            right_on=[STOP_TIMES_TABLE["ROUTE"], STOP_TIMES_TABLE["ORIGIN"],
                      STOP_TIMES_TABLE["DESTIN"]]
        )
        
        table_with_duration.drop([
            "aux_a", "aux_o_a", "aux_b", "aux_o_b",
            "aaa", STOP_TIMES_TABLE["ROUTE"], STOP_TIMES_TABLE["ORIGIN"],
            STOP_TIMES_TABLE["DESTIN"]
        ], axis=1, inplace=True)
        
        table_with_duration[STOP_TIMES_TABLE["TIME_F"]] = table_with_duration.groupby(
            ["fid_route", "stop_a", "order_a", "stop_b", "order_b"]
        )[STOP_TIMES_TABLE["TIME_F"]].transform('sum')
        
        table_with_duration[
            STOP_TIMES_TABLE["TIME_F"]] = table_with_duration[
                STOP_TIMES_TABLE["TIME_F"]].astype(str)
        
        grpby = table_with_duration.drop_duplicates(inplace=False)
        
        return grpby
    
    """
    Get all possible stops pairs - Excluding CIRCULAR ROUTES
    """
    stops_by_route = get_stops_by_route(None)
    
    # Remove WHERE order_a is equal or greater than order_b (invalid trips)
    stops_by_route = stops_by_route[
        stops_by_route["order_a"] < stops_by_route["order_b"]
    ]
    
    # Assign duration of the travel between the stop pairs in each row
    __routes = stops_by_route["fid_route"].unique()
    
    tables_by_route = []
    for r in __routes:
        selStopsByRoute = stops_by_route[stops_by_route["fid_route"] == r]
        new_table = assign_duration_to_trips(selStopsByRoute)
        
        tables_by_route.append(new_table)
    
    """
    Get all possible stops pairs - Only CIRCULAR ROUTES
    """
    stops_by_route_circ = get_stops_by_route(True)
    
    # Remove WHERE order_a is equal to order_b (invalid trips for circular routes)
    # Add a second turn to stops_by_route_circ
    second_circ = stops_by_route_circ.copy()
    second_circ["max"] = second_circ.groupby(
        ["fid_route"])["order_b"].transform('max')
    
    second_circ["order_a"] = second_circ["order_a"] + second_circ["max"]
    second_circ["order_b"] = second_circ["order_b"] + second_circ["max"]
    second_circ.drop("max", axis=1, inplace=True)
    
    third_circ = stops_by_route_circ.copy()
    third_circ["max"] = third_circ.groupby(
        ["fid_route"])["order_b"].transform("max")
    third_circ["order_b"] = third_circ["order_b"] + third_circ["max"]
    third_circ.drop("max", axis=1, inplace=True)
    
    stops_by_route_circ = stops_by_route_circ.append(
        [second_circ, third_circ], ignore_index=True
    )
    
    stops_by_route_circ = stops_by_route_circ[
        stops_by_route_circ["order_a"] < stops_by_route_circ["order_b"]
    ]
    
    __routes = stops_by_route_circ["fid_route"].unique()
    for r in __routes:
        selStopsByRoute = stops_by_route_circ[
            stops_by_route_circ["fid_route"] == r]
        
        new_table = assign_duration_to_trips(selStopsByRoute)
        tables_by_route.append(new_table)
    
    # Send data to PostgreSQL
    engine = alchemy_engine(db)
    
    ltables = []
    for i in range(len(tables_by_route)):
        # Get dataframe shape
        nrows = int(tables_by_route[i].shape[0])
        if not nrows:
            continue
        
        tables_by_route[i].to_sql(
            "{}_{}".format(OUT_TABLE, str(i)), engine, chunksize=10000
        )
        ltables.append("{}_{}".format(OUT_TABLE, str(i)))
    
    tbls_to_tbl(db, ltables, OUT_TABLE + "_notime")
    
    q_to_ntbl(db, OUT_TABLE, (
        "SELECT fid_route, stop_a, order_a, stop_b, order_b, "
        "CAST(split_part(REPLACE({td}, '0 days ', ''), '.', 1) AS Interval) "
        "AS {td} FROM {t}").format(
            td=STOP_TIMES_TABLE["TIME_F"], t=OUT_TABLE + "_notime"
        )
    )
    
    ltables.append(OUT_TABLE + "_notime")
    
    del_tables(db, ltables)
    
    return OUT_TABLE

