"""
ArcGIS Proximity Tools
"""

from __future__ import annotations

import arcpy


def geom_to_buffer(geometry: object | list, buf_distance: float) -> object:
    """
    Buffer one or more ArcPy geometries.

    Parameters
    ----------
    geometry : arcpy.Geometry or list
        Geometry or geometries.
    buf_distance : float
        Distance.

    Returns
    -------
    object
        Buffer, or list of buffers.
    """
    
    geometry = geometry if type(geometry) == list else [geometry]
    
    for g in range(len(geometry)):
        geometry[g] = geometry[g].buffer(buf_distance)
    
    return geometry[0] if len(geometry) == 1 else geometry


def dist_bet_same_points_different_featcls(pntA: str, pntB: str, attrA: str, attrB: str, distField: str = 'distance') -> None:
    """
    Distance between the same points in two feature classes (matched by
    attribute), written to ``pntA``.

    Parameters
    ----------
    pntA : str
        First points (changed in place).
    pntB : str
        Second points.
    attrA : str
        Id field of A.
    attrB : str
        Id field of B.
    distField : str, default 'distance'
        Output field.

    Raises
    ------
    ValueError
        If ids are duplicated.
    """
    
    from glass.esri.rd.shp  import shp_to_lyr
    from glass.esri.tbl.col import add_col
    
    arcpy.env.overwriteOutput = True
    
    # List features in pntA
    lyrA = shp_to_lyr(pntA)
    cursor = arcpy.SearchCursor(lyrA)
    line = cursor.next()
    
    dA = {}
    while line:
        attr = line.getValue(attrA)
        geom = line.Shape.centroid
        
        if attr not in dA:
            dA[attr] = (geom.X, geom.Y)
        
        else:
            raise ValueError(
                'AttrA and AttrB can not have duplicated values'
            )
        
        line = cursor.next()
    
    del cursor
    del line
    
    # Calculate distance between points
    add_col(
        lyrA, distField, "DOUBLE", "6", precision="4"
    )
    
    lyrB = shp_to_lyr(pntB)
    cursor = arcpy.SearchCursor(lyrB)
    line = cursor.next()
    
    dist = {}
    while line:
        attr = line.getValue(attrB)
        
        if attr in dA.keys():
            xa, ya = dA[attr]
            
            geom = line.Shape.centroid
            
            xb, yb = (geom.X, geom.Y)
            
            dist[attr] = ((xb - xa)**2 + (yb - ya)**2)**0.5
        
        line = cursor.next()
    
    del cursor
    del line
    
    cursor = arcpy.UpdateCursor(lyrA)
    for line in cursor:
        attr = line.getValue(attrA)
        
        if attr in dist:
            line.setValue(distField, dist[attr])
            
            cursor.updateRow(line)


def find_point_in_line_by_point(inPoint: object, inLine: object) -> tuple:
    """
    Nearest point of a polyline to a point, with distances and side
    (``queryPointAndDistance``).

    Parameters
    ----------
    inPoint : arcpy.PointGeometry
        Point.
    inLine : arcpy.Polyline
        Line.

    Returns
    -------
    tuple
        (point, distance along, distance, right side).
    """
    
    return inLine.queryPointAndDistance(inPoint)


def distance_to(geom_1: object, geom_2: object) -> float:
    """
    Minimum distance between two ArcPy geometries.

    Parameters
    ----------
    geom_1 : arcpy.Geometry
        First geometry.
    geom_2 : arcpy.Geometry
        Second geometry.

    Returns
    -------
    float
        Distance.
    """
    
    return geom_1.distanceTo(geom_2)


def near_anls(inShp: str, distToShp: str, searchRadius: str | float | None = None, joinData: bool | None = None) -> str:
    """
    Distance to the nearest feature of another layer (``Near``).

    Parameters
    ----------
    inShp : str
        Input (changed in place).
    distToShp : str
        Near features.
    searchRadius : str or float, optional
        Search radius.
    joinData : bool, optional
        Also add location and angle.

    Returns
    -------
    str
        ``inShp``.
    """
    
    arcpy.Near_analysis(
        inShp, distToShp, "" if not searchRadius else searchRadius,
        "NO_LOCATION" if not joinData else "LOCATION",
        "NO_ANGLE", "PLANAR"
    )
    
    return inShp
