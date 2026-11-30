"""
Copy data
"""

from __future__ import annotations

import arcpy


def merge(lst: list[str], outShp: str) -> tuple[str, object]:
    """
    Merge feature classes (``Merge``, adding source info).

    Parameters
    ----------
    lst : list of str
        Inputs.
    outShp : str
        Output.

    Returns
    -------
    tuple
        (``outShp``, ArcPy result).
    """

    mlyr = arcpy.management.Merge(lst, outShp, "", "ADD_SOURCE_INFO")
    
    return outShp, mlyr


def append(inShp: str, targetShp: str) -> None:
    """
    Append features to an existing feature class (``Append``).

    Parameters
    ----------
    inShp : str
        Input.
    targetShp : str
        Target (changed in place).
    """
    
    arcpy.Append_management(
        inShp, targetShp, "NO_TEST", "", ""
    )


def delete(__file: str) -> None:
    """
    Delete a dataset (``Delete``).

    Parameters
    ----------
    __file : str
        Dataset.
    """
    arcpy.Delete_management(__file)


def del_empty_files(folder: str, file_format: str) -> None:
    """
    Delete the feature classes of a folder with no features.

    Parameters
    ----------
    folder : str
        Folder.
    file_format : str
        Extension.
    """
    
    from glass.pys.oss  import lst_ff
    from glass.prop.shp import feat_count
    
    fc = lst_ff(folder, file_format=file_format)
    
    for shp in fc:
        feat_number = feat_count(shp, gisApi='arcpy')
        
        if not feat_number:
            delete(shp)

