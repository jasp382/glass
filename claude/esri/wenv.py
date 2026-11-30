"""
ArcToolbox > Data Management Tools > Workspace
"""

from __future__ import annotations

import arcpy
import os

def create_geodb(workspace: str, name: str) -> str:
    """
    Create a file geodatabase.

    Parameters
    ----------
    workspace : str
        Folder.
    name : str
        Name (``.gdb`` added if missing).

    Returns
    -------
    str
        Geodatabase path.
    """
    
    geoname = name if '.gdb' in name else name + '.gdb'
    
    arcpy.CreateFileGDB_management(workspace, geoname)
    
    return os.path.join(workspace, geoname)


def create_featdts(geodb: str, name: str, epsg_code: int) -> str:
    """
    Create a feature dataset in a geodatabase.

    Parameters
    ----------
    geodb : str
        Geodatabase.
    name : str
        Name.
    epsg_code : int
        EPSG code.

    Returns
    -------
    str
        Feature dataset path.
    """
    
    
    from glass.esri.prop.prj import get_wkt_esri
    
    arcpy.CreateFeatureDataset_management(
        geodb, name,
        get_wkt_esri(epsg_code) if epsg_code != 3857 else os.path.join(
            os.path.dirname(os.path.abspath(__file__)), 'epsg_3857.prj'
        )
    )
    
    return os.path.join(geodb, name)

