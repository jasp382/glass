"""
Compute time distance between features
"""

from __future__ import annotations

def distance_between_catpoints(srcShp: str, facilitiesShp: str, nd: str, speedLimitCol: str, onewayCol: str,
                               outshp: str) -> str:
    """
    Network paths and costs between all source points and facilities (GRASS
    GIS).

    Parameters
    ----------
    srcShp : str
        Source points.
    facilitiesShp : str
        Facility points.
    nd : str
        Network file.
    speedLimitCol : str
        Speed column.
    onewayCol : str
        One-way column.
    outshp : str
        Output line file.

    Returns
    -------
    str
        ``outshp``.
    """
    
    import os
    from glass.pys.oss  import fprop
    from glass.pys.tm   import now_as_str
    from glass.wenv.grs import grass_session
    from glass.dtt.mge  import shps_to_shp
    from glass.prop.shp import feat_count
    
    # Merge Source points and Facilities into the same Feature Class
    SRC_NFEAT      = feat_count(srcShp, gisApi='pandas')
    FACILITY_NFEAT = feat_count(facilitiesShp, gisApi='pandas')

    ws, loc = os.path.dirname(outshp), now_as_str()
    
    POINTS = shps_to_shp([srcShp, facilitiesShp],
        os.path.join(ws, "points_net.shp"),
        api='pandas'
    )
    
    # Open an GRASS GIS Session
    gbase = grass_session(ws, loc=loc, srs=nd)
    
    # Import GRASS GIS Module
    from glass.it.shp          import shp_to_grs, grs_to_shp
    from glass.tbl.attr        import geomattr_to_db
    from glass.dtt.cp.grs      import copy_insame_vector
    from glass.tbl             import category
    from glass.tbl.grs         import add_table, cols_calc
    from glass.mob.grstbx.vnet import network_from_arcs
    from glass.mob.grstbx.vnet import pnts_to_net
    from glass.mob.grstbx.anls import netpath
    
    # Add Data to GRASS GIS
    rdvMain = shp_to_grs(nd)
    pntShp  = shp_to_grs(POINTS)
    
    """Get closest facility layer:"""
    # Connect Points to Network
    newNetwork = pnts_to_net(rdvMain, pntShp, "rdv_points")
    
    # Sanitize Network Table and Cost Columns
    newNetwork = category(
        newNetwork, "rdv_points_time", "add",
        LyrN="3", geomType="line"
    )
    
    add_table(newNetwork, (
        "cat integer,kph double precision,length double precision,"
        "ft_minutes double precision,"
        "tf_minutes double precision,oneway text"
    ), lyrN=3)
    
    copy_insame_vector(newNetwork, "kph", speedLimitCol, 3, geomType="line")
    copy_insame_vector(newNetwork, "oneway",  onewayCol, 3, geomType="line")
    
    geomattr_to_db(
        newNetwork, "length", "length", "line",
        createCol=False, unit="meters", lyrN=3
    )
    
    cols_calc(newNetwork, "kph", "3.6", "kph IS NULL", lyrN=3)
    cols_calc(
        newNetwork, "ft_minutes",
        "(length * 60) / (kph * 1000.0)",
        "ft_minutes IS NULL", lyrN=3
    )
    cols_calc(
        newNetwork, "tf_minutes",
        "(length * 60) / (kph * 1000.0)",
        "tf_minutes IS NULL", lyrN=3
    )
    
    # Exagerate Oneway's
    cols_calc(newNetwork, "ft_minutes", "1000", "oneway = 'TF'", lyrN=3)
    cols_calc(newNetwork, "tf_minutes", "1000", "oneway = 'FT'", lyrN=3)
    
    # Produce result
    result = netpath(
        newNetwork, "", "ft_minutes", "tf_minutes", fprop(outshp, 'fn'),
        arcLyr=3, nodeLyr=2
    )
    
    return grs_to_shp(result, outshp, geomType="line", lyrN=3)

