"""
Break Operations
"""

from __future__ import annotations

def shply_break_lines_on_points(lineShp: str, pointShp: str, lineIdInPntShp: str, splitedShp: str) -> str:
    """
    Split lines at point locations with Shapely.

    Parameters
    ----------
    lineShp : str
        Line file.
    pointShp : str
        Point file; points must lie on the lines.
    lineIdInPntShp : str
        Column of the points with the FID of the line they lie on.
    splitedShp : str
        Output file.

    Returns
    -------
    str
        ``splitedShp``.
    """
    
    from shapely.ops      import split
    from shapely.geometry import Point, LineString
    from glass.rd.shp     import shp_to_obj
    from glass.dtt.pd.dagg    import col_list_val_to_row
    from glass.prop.prj   import shp_epsg
    from glass.wt.shp     import df_to_shp
    from glass.pd         import dict_to_df
    
    srs_code = shp_epsg(lineShp)
    
    # Sanitize line geometry
    def fix_line(line, point):
        buff = point.buffer(0.0001)
        
        splitLine = split(line, buff)
        
        nline = LineString(
            list(splitLine[0].coords) + list(point.coords) +
            list(splitLine[-1].coords)
        )
        
        return nline
    
    pnts  = shp_to_obj(pointShp)
    lines = shp_to_obj(lineShp, output='dict')
    
    # Split Rows
    def split_geom(row):
        # Get related line
        rel_line = lines[row[lineIdInPntShp]]
        
        if type(rel_line["GEOM"]) != list:
            line_geom = fix_line(rel_line["GEOM"], row.geometry)
            
            split_lines = split(line_geom, row.geometry)
            
            lines[row[lineIdInPntShp]]["GEOM"] = [l for l in split_lines]
        
        else:
            for i in range(len(rel_line["GEOM"])):
                if rel_line["GEOM"][i].distance(row.geometry) < 1e-8:
                    line_geom = fix_line(rel_line["GEOM"][i], row.geometry)
                    split_lines = split(line_geom, row.geometry)
                    split_lines = [l for l in split_lines]
                    
                    lines[row[lineIdInPntShp]]["GEOM"][i] = split_lines[0]
                    lines[row[lineIdInPntShp]]["GEOM"] += split_lines[1:]
                    
                    break
                
                else:
                    continue
        return row
    
    pnts = pnts.apply(lambda x: split_geom(x), axis=1)
    
    # Result to Dataframe
    linesDf = dict_to_df(lines)
    
    # Where GEOM is a List, create a new row for each element in list
    linesDf = col_list_val_to_row(
        linesDf, "GEOM", geomCol="GEOM", epsg=srs_code
    )
    
    # Save result
    return df_to_shp(linesDf, splitedShp)


"""
V.edit possibilities
"""
def vedit_break(inShp: str, pntBreakShp: str, geomType: str = 'point,line,boundary,centroid') -> None:
    """
    Break the lines of a GRASS GIS vector at the coordinates of points (``v.edit
    tool=break``).

    Parameters
    ----------
    inShp : str
        GRASS vector (changed in place).
    pntBreakShp : str
        GRASS point vector with the break locations.
    geomType : str, optional
        Feature types to edit.
    """
    
    import os
    from grass.pygrass.modules import Module
    
    # Iterate over pntBreakShp to get all coords
    if os.path.isfile(pntBreakShp):
        from glass.rd.shp import points_to_list
        
        lstPnt = points_to_list(pntBreakShp)
    else:
        from grass.pygrass.vector import VectorTopo
        
        pnt = VectorTopo(pntBreakShp)
        pnt.open(mode='r')
        lstPnt = [f"{str(p.x)},{str(p.y)}" for p in pnt]
    
    # Run v.edit
    m = Module(
        "v.edit", map=inShp, type=geomType, tool="break",
        coords=lstPnt,
        overwrite=True, run_=False, quiet=True
    )
    
    m()


def v_break_at_points(workspace: str, loc: str, lineShp: str, pntShp: str, db: str, srs: int,
                      out_correct: str, out_tocorrect: str) -> None:
    """
    Break lines at points with GRASS GIS ``v.edit`` and clean the result in
    PostGIS.

    Parameters
    ----------
    workspace : str
        Folder for the GRASS location.
    loc : str
        Location name.
    lineShp : str
        Line file.
    pntShp : str
        Point file.
    db : str
        PostgreSQL database (recreated).
    srs : int
        EPSG code.
    out_correct : str
        Output with the lines broken correctly.
    out_tocorrect : str
        Output with the lines that still need manual correction.

    Notes
    -----
    Experimental: GRASS GIS always breaks the first line it finds.
    """
    
    import os
    from glass.it.db    import shp_to_psql
    from glass.it.shp   import dbtbl_to_shp
    from glass.wenv.grs import grass_session
    from glass.pys.oss  import fprop
    from glass.sql.db   import create_pgdb
    from glass.sql.q    import q_to_ntbl
    
    tmpFiles = os.path.join(workspace, loc)
    
    gbase = grass_session(workspace, loc=loc, srs=srs)
    
    from glass.it.shp import shp_to_grs, grs_to_shp
    
    grsLine = shp_to_grs(
        lineShp, fprop(lineShp, 'fn', forceLower=True)
    )
    
    vedit_break(grsLine, pntShp, geomType='line')
    
    LINES = grs_to_shp(grsLine, os.path.join(
        tmpFiles, grsLine + '_v1.shp'), 'line')
    
    # Sanitize output of v.edit.break using PostGIS
    create_pgdb(db, overwrite=True)
    
    lt = shp_to_psql(db, LINES, srs=srs, api="ogr2ogr")
    
    # Delete old/original lines and stay only with the breaked one
    Q = (
        f"SELECT {lt}.*, foo.cat_count FROM {lt} INNER JOIN ("
            "SELECT cat, COUNT(cat) AS cat_count, "
            "MAX(ST_Length(geom)) AS max_len "
            f"FROM {lt} GROUP BY cat"
        f") AS foo ON {lt}.cat = foo.cat "
        "WHERE foo.cat_count = 1 OR foo.cat_count = 2 OR ("
            f"foo.cat_count = 3 AND ST_Length({lt}.geom) <= foo.max_len)"
    )
    
    CORR_LINES = q_to_ntbl(db, f"{lt}_corrected", Q, api='psql')
    
    # TODO: Delete Rows that have exactly the same geometry
    
    # Highlight problems that the user must solve case by case
    Q = (
        f"SELECT {lt}.*, foo.cat_count FROM {lt} INNER JOIN ("
            f"SELECT cat, COUNT(cat) AS cat_count "
            f"FROM {lt} "
            "GROUP BY cat"
        f") AS foo ON {lt}.cat = foo.cat "
        f"WHERE foo.cat_count > 3"
    )
    
    ERROR_LINES = q_to_ntbl(db, f"{lt}_not_corr", Q, api='psql')
    
    dbtbl_to_shp(
        db, CORR_LINES, "geom", out_correct,
        api="pgsql2shp"
    )
    
    dbtbl_to_shp(
        db, ERROR_LINES, "geom", out_tocorrect,
        api="pgsql2shp"
    )


def break_lines_on_points(lineShp: str, pntShp: str, outShp: str, lnhidonpnt: str, api: str = 'shply', db: str | None = None) -> str:
    """
    Split lines at point locations.

    Parameters
    ----------
    lineShp : str
        Line file.
    pntShp : str
        Point file.
    outShp : str
        Output file.
    lnhidonpnt : str
        Column of the points with the id of their line.
    api : str, default 'shply'
        ``'shply'`` (Shapely) or ``'psql'`` (PostGIS).
    db : str, optional
        PostgreSQL database (``psql``).

    Returns
    -------
    str
        ``outShp``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """
    
    if api == 'shply':
        result = shply_break_lines_on_points(
            lineShp, pntShp, lnhidonpnt, outShp)
    
    elif api == 'psql':
        from glass.pys.oss    import fprop
        from glass.sql.db     import create_pgdb
        from glass.it.db      import shp_to_psql
        from glass.it.shp     import dbtbl_to_shp
        from glass.gp.brk.sql import split_lines_on_pnt
        
        # Create DB
        if not db:
            db = create_pgdb(fprop(lineShp, 'fn', forceLower=True))
        
        else:
            from glass.prop.sql import db_exists

            isDb = db_exists(db)
            
            if not isDb:
                db = create_pgdb(db)
        
        # Send Data to BD
        lnhTbl = shp_to_psql(db, lineShp, api="ogr2ogr")
        pntTbl = shp_to_psql(db,  pntShp, api="ogr2ogr")
        
        # Get result
        outTbl = split_lines_on_pnt(
            db, lnhTbl, pntTbl,
            fprop(outShp, 'fn', forceLower=True),
            lnhidonpnt, 'gid'
        )
        
        # Export result
        result = dbtbl_to_shp(
            db, outTbl, "geom", outShp, inDB='psql', tableIsQuery=None,
            api="pgsql2shp"
        )
    
    else:
        raise ValueError(f"API {api} is not available")
    
    return result

