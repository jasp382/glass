"""
Produce indicators
"""

from __future__ import annotations


def points_by_pop(pnt_tbl: str, pop_tbl: str, id_pop: str, pop_col: str, outcol: str, countpnt: str = 'npnt') -> str:
    """
    SQL query computing the number of points per 1000 inhabitants of each
    population polygon.

    Parameters
    ----------
    pnt_tbl : str
        Point table.
    pop_tbl : str
        Population polygon table.
    id_pop : str
        Polygon id column.
    pop_col : str
        Population column.
    outcol : str
        Output column.
    countpnt : str, default 'npnt'
        Point count column.

    Returns
    -------
    str
        SQL query.
    """

    q = (
        "SELECT mtbl.*, "
        "CASE "
            f"WHEN jtbl.{countpnt} IS NULL "
            f"THEN 0 else jtbl.{countpnt} "
        f"END AS {countpnt} "
        "CASE "
            f"WHEN jtbl.{countpnt} IS NULL "
            f"THEN 0 ELSE (jtbl.{countpnt} /mtbl.{pop_col}) * 10000 "
        f"END AS {outcol} "
        f"FROM {pop_tbl} AS mtbl "
        "LEFT JOIN ("
            f"SELECT tpop.{id_pop}, COUNT({id_pop}) AS {countpnt} "
            f"FROM freg_pop AS tpop, {pnt_tbl} AS ptbl "
            "WHERE ST_Contains(tpop.geom, ptbl.geom) "
            f"GROUP BY tpop.{id_pop}"
        ") AS jtbl "
        f"ON mtbl.{id_pop} = jtbl.{id_pop}"
    )

    return q



def npoints_within_radius(main_tbl: str, main_pk: str, poly_tbl: str, poly_fk: str, pnt_tbl: str, radius: float, outcol: str) -> str:
    """
    SQL query counting, by map unit, the sub-units whose centroid has a point
    within a radius (e.g. recycling points within 100 m).

    Parameters
    ----------
    main_tbl : str
        Map units table.
    main_pk : str
        Map unit id column.
    poly_tbl : str
        Sub-units table.
    poly_fk : str
        Column of the sub-units with the map unit id.
    pnt_tbl : str
        Point table.
    radius : float
        Radius.
    outcol : str
        Output column.

    Returns
    -------
    str
        SQL query.
    """

    q = (
        f"SELECT mb.*, jb.{outcol} "
        f"FROM {main_tbl} AS mb "
        "LEFT JOIN ("
	        f"SELECT b.{poly_fk}, COUNT(b.{poly_fk}) AS neco"
	        f"FROM {poly_tbl} AS b"
	        f"INNER JOIN {pnt_tbl} AS n"
	        f"ON ST_DWithin(ST_Centroid(b.geom), n.geom, {radius})"
	        f"GROUP BY b.{poly_fk}"
        f") AS jb ON mb.{main_pk} = jb.{poly_fk}"
    )

    return q


def areaperc_by_polygon(main_tbl: str, geom_tbl: str, whr_geom: str | None = None) -> str:
    """
    SQL query with the percentage of each map unit covered by some land-cover
    polygons (e.g. forest per parish).

    Parameters
    ----------
    main_tbl : str
        Map units table (``idfreg``, ``geom``).
    geom_tbl : str
        Land-cover table (COS 2018 columns).
    whr_geom : str, optional
        Condition on the land-cover polygons.

    Returns
    -------
    str
        SQL query.

    Notes
    -----
    Written for a specific schema (``idfreg``, ``cos2018_n1``).
    """

    q = (
        "SELECT mt.*, "
        "(jfreg.iarea / ST_Area(mfreg.geom)) * 100 AS forestarea "
        f"FROM {main_tbl} AS mt "
        "LEFT JOIN ("
	        "SELECT mtbl.idfreg, "
	        "SUM(ST_Area(ST_Intersection(mtbl.geom, jtbl.geom))) AS iarea "
	        f"FROM {main_tbl} AS mtbl"
	        "LEFT JOIN ("
		        "SELECT cos2018_n1, n1, (ST_Dump(geom)).geom AS geom "
		        "FROM ("
			        "SELECT cos2018_n1, n1, "
			        "ST_UnaryUnion(ST_Collect(geom)) AS geom "
			        f"FROM {geom_tbl} "
			        #"WHERE n1='5' "
			        "GROUP BY cos2018_n1, n1"
		        ") AS foo"
	        ") AS jtbl "
	        "ON ST_Intersects(mtbl.geom, jtbl.geom) "
	        "GROUP BY mtbl.idfreg "
        ") AS jfreg ON mfreg.idfreg = jfreg.idfreg"
    )

    return q


def meantime_to_pnt() -> str:
    """
    SQL query with the population-weighted mean time to the nearest hospital by
    parish.

    Returns
    -------
    str
        SQL query.

    Notes
    -----
    Hard-coded to a specific schema (``bgri``, ``wthgen_nd``, ``popres``).
    """

    q = (
        "SELECT mtbl.*, jtbl.timehosp FROM "
        "freg_cmb2 AS mtbl " 
        "LEFT JOIN ("
	        "SELECT bgri.idfreg, "
	        "SUM(((wthgen_nd * popres) / bgri_j.icol) * wthgen_nd) AS timehosp "
	        "FROM bgri "
	        "INNER JOIN ("
		        "SELECT idfreg, SUM(wthgen_nd * popres) AS icol "
		        "FROM bgri "
		        "GROUP BY idfreg"
	        ") AS bgri_j ON bgri.idfreg = bgri_j.idfreg "
	        "GROUP BY bgri.idfreg"
        ") AS jtbl "
        "ON mtbl.idfreg = jtbl.idfreg"
    )

    return q

