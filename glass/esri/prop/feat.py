"""
Feature Class Properties
"""

from __future__ import annotations

import arcpy

def get_gtype(fc: str) -> str:
    """
    Geometry type of a feature class.

    Parameters
    ----------
    fc : str
        Feature class.

    Returns
    -------
    str
        ``Point``, ``Polyline``, ``Polygon``...
    """
    
    return arcpy.Describe(fc).ShapeType

def feat_count(shp: str) -> int:
    """
    Number of features.

    Parameters
    ----------
    shp : str
        Feature class.

    Returns
    -------
    int
        Count.
    """
    
    return int(arcpy.GetCount_management(lyr).getOutput(0))


def get_ext(shp: str) -> tuple[float, float, float, float]:
    """
    Extent of a feature class.

    Parameters
    ----------
    shp : str
        Feature class.

    Returns
    -------
    tuple of float
        (left, right, bottom, top).
    """
    
    descObj = arcpy.Describe(shp)
        
    EXT = [
        descObj.extent.XMin, descObj.extent.XMax,
        descObj.extent.YMin, descObj.extent.YMax
    ]
    
    return EXT


"""
Single Features
"""

def get_feat_area(instance: object, shapeFld: str) -> float:
    """
    Area of the geometry of a cursor row.

    Parameters
    ----------
    instance : object
        Cursor row.
    shapeFld : str
        Shape field.

    Returns
    -------
    float
        Area.
    """
    return float(instance.getValue(shapeFld).area)

