"""
Tools to measure Time Distances using GTFS Data
"""

from __future__ import annotations

def timedist_stopsPairs(db: str, GTFS_SCHEMA: dict, outfile: str) -> str:
    """
    Mean travel time between consecutive stops of each route (GTFS).

    Parameters
    ----------
    db : str
        GTFS database.
    GTFS_SCHEMA : dict
        ``TRIPS``, ``ROUTES`` and ``STOP_TIMES`` tables and columns.
    outfile : str
        Output table (``route | origin | o_order | destination | d_order |
        duration``).

    Returns
    -------
    str
        ``outfile``.
    """
    
    from glass.sql.q import q_to_obj
    from glass.wt    import obj_to_tbl
    
    SQL_QUERY = (
        "SELECT route, origin, o_order, destination, d_order, AVG(duration) AS duration FROM ("
            "SELECT foo.*, (foo.time_arrival - foo.time_departure) AS duration FROM ("
                "SELECT {tripid}, {stopid} AS origin, {stp_order} AS o_order, "
                "LEAD({stopid}) OVER(PARTITION BY {tripid} ORDER BY {tripid}, {stp_order}) AS destination, "
                "LEAD({stp_order}) OVER(PARTITION BY {tripid} ORDER BY {tripid}, {stp_order}) AS d_order, "
                "TO_TIMESTAMP({dep_time}, 'HH24:MI:SS') AS time_departure, "
                "LEAD(TO_TIMESTAMP({arr_time}, 'HH24:MI:SS')) OVER("
                    "PARTITION BY {tripid} ORDER BY {tripid}, {stp_order}) AS time_arrival, "
                "{route_name} AS route FROM {stopTm} INNER JOIN ("
                    "SELECT {tripsT}.{Ttripsid} AS trip_fid, "
                    "{routesT}.{route_name} FROM {tripsT} INNER JOIN {routesT} ON "
                    "{tripsT}.{Ttrouteid} = {routesT}.{Rrouteid}"
                ") AS trips_routes ON {stopTm}.{tripid} = trips_routes.trip_fid "
                "ORDER BY {tripid}, {stp_order}"
            ") AS foo "
            "WHERE time_arrival IS NOT NULL "
            "ORDER BY {tripid}, o_order"
        ") AS allods "
        "GROUP BY route, origin, o_order, destination, d_order "
        "ORDER BY route, o_order"
    ).format(
        tripid     = GTFS_SCHEMA["STOP_TIMES"]["TRIP_ID"],
        stopid     = GTFS_SCHEMA["STOP_TIMES"]["STOP_ID"],
        stp_order  = GTFS_SCHEMA["STOP_TIMES"]["ORDER"],
        dep_time   = GTFS_SCHEMA["STOP_TIMES"]["DEPARTURE"],
        arr_time   = GTFS_SCHEMA["STOP_TIMES"]["ARRIVAL"],
        stopTm     = GTFS_SCHEMA["STOP_TIMES"]["TNAME"],
        route_name = GTFS_SCHEMA["ROUTES"]["ROUTE_NAME"],
        routesT    = GTFS_SCHEMA["ROUTES"]["TNAME"],
        Rrouteid   = GTFS_SCHEMA["ROUTES"]["ROUTE_ID"],
        Ttrouteid  = GTFS_SCHEMA["TRIPS"]["ROUTE_ID"],
        tripsT     = GTFS_SCHEMA["TRIPS"]["TNAME"],
        Ttripsid   = GTFS_SCHEMA["TRIPS"]["TRIP_ID"]
    )
    
    table = q_to_obj(db, SQL_QUERY)
    
    return obj_to_tbl(table, outfile)

