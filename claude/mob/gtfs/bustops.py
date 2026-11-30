"""
Methods related with BUS Stops
"""

from __future__ import annotations

def get_isValidDestination_table(db: str, stopsTable: str, stopsId: str, stopsGeom: str, stopsRoute: str,
                                 isochronesTable: str, isoStop: str, isoGeom: str, outTable: str) -> str:
    """
    Table telling whether a stop is a valid destination for each route: true
    when its isochrone intersects any stop of the route (PostGIS).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    stopsTable : str
        Stops table.
    stopsId : str
        Stop id column.
    stopsGeom : str
        Stop geometry column.
    stopsRoute : str
        Route column.
    isochronesTable : str
        Isochrones table.
    isoStop : str
        Stop column of the isochrones.
    isoGeom : str
        Isochrone geometry column.
    outTable : str
        Output table (``route | stop_b | isValid``).

    Returns
    -------
    str
        ``outTable``.
    """
    
    from glass.sql.q import q_to_ntbl
    
    q = (
        "SELECT {routeF}, stop_b, "
        "MAX(CASE WHEN bool_intersect IS true THEN 1 ELSE 0 END) AS bintersect "
        "FROM ("
            "SELECT stops1.{routeF}, stops1.{stopF} AS stop_a, "
            "stops1.stop_geom AS stop_geom, "
            "stops2.{stopF} AS stop_b, stops2.iso_geom AS iso_geom, "
            "ST_Intersects(stops1.stop_geom, stops2.iso_geom) AS bool_intersect "
            "FROM ("
                "SELECT {routeF}, {stopF}, {stopG} AS stop_geom FROM {t} "
                "GROUP BY {routeF}, {stopF}, {stopG}"
            ") AS stops1, ("
                "SELECT stops.{stopF}, {isoT}.{isoG} AS iso_geom FROM ("
                    "SELECT {stopF}, {stopG} FROM {t} GROUP BY {stopF}, {stopG}"
                ") AS stops INNER JOIN {isoT} ON stops.{stopF} = {isoT}.{isoID}"
            ") AS stops2"
        ") AS foo GROUP BY {routeF}, stop_b"
    ).format(
        routeF=stopsRoute, stopF=stopsId, stopG=stopsGeom,
        isoT=isochronesTable, isoG=isoGeom, t=stopsTable,
        isoID=isoStop
    )
    
    q_to_ntbl(db, outTable, q)
    
    return outTable


def get_nearStopTable(db: str, stopsTable: str, stopsId: str, stopsGeom: str, stopsRoute: str, outT: str) -> str:
    """
    Distance from each stop to the nearest stop of every other route (PostGIS).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    stopsTable : str
        Stops table.
    stopsId : str
        Stop id column.
    stopsGeom : str
        Stop geometry column.
    stopsRoute : str
        Route column.
    outT : str
        Output table.

    Returns
    -------
    str
        ``outT``.
    """
    
    from glass.sql.q import q_to_ntbl
    
    q = (
        "SELECT * FROM ("
            f"SELECT {stopsRoute}, stop_b, "
            "CASE WHEN distance = MIN(distance) OVER("
                f"PARTITION BY {stopsRoute}, stop_b) "
                "THEN stop_a ELSE NULL END AS stop_a, "
            "CASE WHEN distance = MIN(distance) OVER("
                f"PARTITION BY {stopsRoute}, stop_b) "
                "THEN distance ELSE NULL END AS distance "
            "FROM ("
                f"SELECT {stopsRoute}, stop_a, stop_a_geom, stop_b, stop_b_geom, "
                "ST_Distance(stop_a_geom, stop_b_geom) AS distance "
                "FROM ("
                    f"SELECT {stopsRoute}, {stopsId} AS stop_a, {stopsGeom} AS stop_a_geom "
                    f"FROM {stopsTable} GROUP BY {stopsRoute}, {stopsId}, {stopsGeom}"
                ") AS stops1, ("
                    f"SELECT {stopsId} AS stop_b, {stopsGeom} AS stop_b_geom "
                    f"FROM {stopsTable} GROUP BY {stopsId}, {stopsGeom}"
                ") AS stops2"
            ") AS foo"
        ") AS foo2 "
        "WHERE stop_a IS NOT NULL"
    )
    
    q_to_ntbl(db, outT, q)
    
    return outT

