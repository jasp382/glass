"""
Feature Classes
"""

from __future__ import annotations

import arcpy

def create_feat_class(feature_class: str, geom: str, prj: object) -> str:
    """
    Create an empty feature class (``CreateFeatureclass``).

    Parameters
    ----------
    feature_class : str
        Output path.
    geom : str
        Geometry type (``POINT``, ``POLYLINE``, ``POLYGON``).
    prj : object
        Spatial reference.

    Returns
    -------
    str
        ``feature_class``.
    """
    
    import os
    
    if type(prj) == int:
        from glass.esri.prop.prj import get_wkt_esri
        __prj = get_wkt_esri(prj)
    
    else:
        __prj = prj
    
    arcpy.CreateFeatureclass_management(
        out_path=os.path.dirname(feature_class),
        out_name=os.path.basename(feature_class), 
        geometry_type=geom,
        spatial_reference=__prj
    )
    
    return feature_class
