"""
Geometry conversion tools using ArcGIS (``arcpy``).
"""

from __future__ import annotations

import arcpy


"""
Deal with conversion between Geometric Primitives
"""

def feat_to_pnt(shp: str, o: str, pnt_position: str = "CENTROID") -> str:
    """
    Features to points (``FeatureToPoint``).

    Parameters
    ----------
    shp : str
        Input.
    o : str
        Output.
    pnt_position : str, default "CENTROID"
        ``'CENTROID'`` or ``'INSIDE'``.

    Returns
    -------
    str
        ``o``.
    """
    
    arcpy.FeatureToPoint_management(shp, o, pnt_position)
    
    return o


def vertex_to_point(shp: str, o: str) -> str:
    """
    Feature vertices to points (``FeatureVerticesToPoints``).

    Parameters
    ----------
    shp : str
        Input.
    o : str
        Output.

    Returns
    -------
    str
        ``o``.
    """
    
    arcpy.FeatureVerticesToPoints_management(
        in_features=shp, 
        out_feature_class=o, 
        point_location="ALL"
    )
    
    return o

def polygons_from_points(inputPnt: str, outputPol: str, prj: object, POLYGON_FIELD: str, ORDER_FIELD: str | None = None) -> None:
    """
    Build one polygon per group of points, joining the points by an order field
    (or reading order).

    Parameters
    ----------
    inputPnt : str
        Point feature class.
    outputPol : str
        Output polygon feature class.
    prj : object
        Spatial reference.
    POLYGON_FIELD : str
        Field identifying the polygon of each point.
    ORDER_FIELD : str, optional
        Position of the point in its polygon.
    """
    
    from glass.esri.rd.shp     import shp_to_lyr
    from glass.esri.dp.featcls import create_feat_class
    from glass.esri.tbl.col   import add_col
    from glass.esri.prop.cols  import type_fields
    
    arcpy.env.overwriteOutput = True
    
    # TODO: Check Geometry of the Inputs
    
    # List all point
    pntLyr = shp_to_lyr(inputPnt)
    cursor = arcpy.SearchCursor(pntLyr)
    line   = cursor.next()
    
    lPnt = {}
    cnt = 0
    while line:
        # Get Point Geom
        pnt = line.Shape.centroid
        # Get Polygon Identification
        polygon = line.getValue(POLYGON_FIELD)
        # Get position in the polygon
        order = line.getValue(ORDER_FIELD) if ORDER_FIELD else cnt
        
        # Store data
        if polygon not in lPnt.keys():
            lPnt[polygon] = {order : (pnt.X, pnt.Y)}
        
        else:
            lPnt[polygon].update({order : (pnt.X, pnt.Y)})
        
        line = cursor.next()
        cnt += 1
    
    del line
    del cursor
    
    # Write Output
    create_feat_class(
        outputPol, "POLYGON", prj
    )
    
    outLyr = shp_to_lyr(outputPol)
    
    # Add polygon ID
    fieldsPnt = type_fields(pntLyr)
    
    POLYGON_FIELD_TYPE = "TEXT" if fieldsPnt[POLYGON_FIELD] == 'String' \
        else "SHORT" if fieldsPnt[POLYGON_FIELD] == 'Integer' else \
        "TEXT"
    POLYGON_FIELD_PRECISION = 50 if POLYGON_FIELD_TYPE == "TEXT" else \
        15
    
    add_col(
        outLyr, POLYGON_FIELD,
        POLYGON_FIELD_TYPE,
        POLYGON_FIELD_PRECISION
    )   
    
    cursor = arcpy.InsertCursor(outLyr)
    
    # Add Polygons
    point = arcpy.CreateObject("Point")
    for polygon in lPnt:
        vector = arcpy.CreateObject("Array")
        
        pnt_order = lPnt[polygon].keys()
        pnt_order.sort()
        
        for p in pnt_order:
            point.ID = p
            point.X = lPnt[polygon][p][0]
            point.Y = lPnt[polygon][p][1]
            vector.add(point)
        
        # Add last point
        point.X = lPnt[polygon][pnt_order[0]][0]
        point.Y = lPnt[polygon][pnt_order[0]][1]
        vector.add(point)
        
        new_row = cursor.newRow()
        new_row.Shape = vector
        
        new_row.setValue(POLYGON_FIELD, str(polygon))
        
        cursor.insertRow(new_row)
        
        vector = 0

