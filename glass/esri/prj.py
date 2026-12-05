"""
Manage SRS with ArcGIS
"""

from __future__ import annotations

import arcpy

def project(inShp: str, outShp: str, outEPSG: int) -> str:
    """
    Reproject a feature class (``Project``).

    Parameters
    ----------
    inShp : str
        Input.
    outShp : str
        Output.
    outEPSG : int
        Output EPSG code.

    Returns
    -------
    str
        ``outShp``.
    """
    
    from glass.esri.rd.shp         import shp_to_lyr
    from glass.esri.prop.prj import get_wkt_esri
    
    layer = shp_to_lyr(inShp)
    srs_obj = get_wkt_esri(outEPSG)
    
    arcpy.Project_management(layer, outShp, srs_obj)
    
    return outShp


def shpFolder_project(shpFolder: str, outFolder: str, outEpsg: int) -> None:
    """
    Reproject every feature class of a folder.

    Parameters
    ----------
    shpFolder : str
        Input folder.
    outFolder : str
        Output folder.
    outEpsg : int
        Output EPSG code.
    """
    
    import os
    
    arcpy.env.workspace = shpFolder
    
    fcs = arcpy.ListFeatureClasses()
    
    for shp in fcs:
        project(os.path.join(shpFolder, shp), os.path.join(outFolder, shp),
                outEpsg)


def transform_object(geom: object, outepsg: int) -> object:
    """
    Reproject an ArcPy geometry.

    Parameters
    ----------
    geom : arcpy.Geometry
        Geometry.
    outepsg : int
        Output EPSG code.

    Returns
    -------
    object
        Reprojected geometry.
    """
    from glass.esri.prop.prj import get_wkt_esri
    
    srsObj = get_wkt_esri(outepsg)
    
    return geom.projectAs(srsObj)


def transform_geomdict(inGeom: list[dict], outEpsg: int, geomK: str = "GEOM") -> list[dict]:
    """
    Reproject the geometries stored in a list of dicts.

    Parameters
    ----------
    inGeom : list of dict
        Records with a geometry key.
    outEpsg : int
        Output EPSG code.
    geomK : str, default "GEOM"
        Geometry key.

    Returns
    -------
    list of dict
        Records with reprojected geometries.
    """
    
    from glass.esri.prop.prj import get_wkt_esri
    
    srs_obj = get_wkt_esri(outEpsg)
    
    outGeom = {}
    for k in inGeom:
        outGeom[k] = {
            geomK : inGeom[k][geomK].projectAs(srs_obj)
        }
    
    return outGeom

