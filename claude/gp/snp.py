"""
Snapping
"""

from __future__ import annotations


def snap_points_to_near_line(lineShp: str, pointShp: str, epsg: int, workGrass: str, outPoints: str,
                             location: str = 'overlap_pnts', api: str = 'grass',
                             movesShp: str | None = None) -> str:
    """
    Move each point to the nearest position on the nearest line.

    Parameters
    ----------
    lineShp : str
        Line file.
    pointShp : str
        Point file.
    epsg : int
        EPSG code.
    workGrass : str
        Folder for the GRASS location.
    outPoints : str
        Output point file.
    location : str, default 'overlap_pnts'
        GRASS location name.
    api : str, default 'grass'
        ``'grass'`` or ``'saga'``.
    movesShp : str, optional
        Output with the displacement lines (SAGA).

    Returns
    -------
    str
        ``outPoints``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """
    
    if api == 'grass':
        """
        Uses GRASS GIS to find near lines.
        """
        
        import os;          import numpy
        from geopandas      import GeoDataFrame
        from glass.pys.oss  import fprop
        from glass.wenv.grs import grass_session
        from glass.rd.shp   import shp_to_obj
        from glass.wt.shp   import df_to_shp
    
        # Create GRASS GIS Location
        grassBase = grass_session(workGrass, loc=location, srs=epsg)
    
        # Import some GRASS GIS tools
        from glass.gp.prox  import grs_near as near
        from glass.tbl.attr import geomattr_to_db
        from glass.it.shp   import shp_to_grs, grs_to_shp
    
        # Import data into GRASS GIS
        grsLines = shp_to_grs(
            lineShp, fprop(lineShp, 'fn', forceLower=True)
        )
    
        grsPoint = shp_to_grs(
            pointShp, fprop(pointShp, 'fn', forceLower=True)
        )
    
        # Get distance from points to near line
        near(grsPoint, grsLines, nearCatCol="tocat", nearDistCol="todistance")
    
        # Get coord of start/end points of polylines
        geomattr_to_db(grsLines, ['sta_pnt_x', 'sta_pnt_y'], 'start', 'line')
        geomattr_to_db(grsLines, ['end_pnt_x', 'end_pnt_y'],   'end', 'line')
    
        # Export data from GRASS GIS
        ogrPoint = grs_to_shp(grsPoint, os.path.join(
            workGrass, grsPoint + '.shp', 'point', asMultiPart=True
        ))

        ogrLine = grs_to_shp(grsLines, os.path.join(
            workGrass, grsLines + '.shp', 'point', asMultiPart=True
        ))
    
        # Points to GeoDataFrame
        pntDf = shp_to_obj(ogrPoint)
        # Lines to GeoDataFrame
        lnhDf = shp_to_obj(ogrLine)
    
        # Erase unecessary fields
        pntDf.drop(["todistance"], axis=1, inplace=True)
        lnhDf.drop([c for c in lnhDf.columns.values if c != 'geometry' and 
                    c != 'cat' and c != 'sta_pnt_x' and c != 'sta_pnt_y' and 
                    c != 'end_pnt_x' and c != 'end_pnt_y'],
                    axis=1, inplace=True)
    
        # Join Geometries - Table with Point Geometry and Geometry of the 
        # nearest line
        resultDf = pntDf.merge(
            lnhDf, how='inner', left_on='tocat', right_on='cat')
    
        # Move points
        resultDf['geometry'] = [geoms[0].interpolate(
            geoms[0].project(geoms[1])
        ) for geoms in zip(resultDf.geometry_y, resultDf.geometry_x)]
    
        resultDf.drop(["geometry_x", "geometry_y", "cat_x", "cat_y"],
                      axis=1, inplace=True)
    
        resultDf = GeoDataFrame(
            resultDf, crs={"init" : 'epsg:{}'.format(epsg)}, geometry="geometry"
        )
    
        # Check if points are equal to any start/end points
        resultDf["x"] = resultDf.geometry.x
        resultDf["y"] = resultDf.geometry.y
    
        resultDf["check"] = numpy.where(
            (resultDf["x"] == resultDf["sta_pnt_x"]) & (resultDf["y"] == resultDf["sta_pnt_y"]),
            1, 0
        )
    
        resultDf["check"] = numpy.where(
            (resultDf["x"] == resultDf["end_pnt_x"]) & (resultDf["y"] == resultDf["end_pnt_y"]),
            1, 0
        )
    
        # To file
        df_to_shp(resultDf, outPoints)
    
    elif api == 'saga':
        """
        Snap Points to Lines using SAGA GIS
        """
        
        from glass.pys  import execmd

        mv="" if not movesShp else f" -MOVES {movesShp}"
        
        cmd = (
            f"saga_cmd shapes_points 19 -INPUT {pointShp} "
            f"-SNAP {lineShp} "
            f"-OUTPUT {outPoints}{mv}"
        )
        
        outcmd = execmd(cmd)
    
    else:
        raise ValueError(f"{api} is not available!")
    
    return outPoints

