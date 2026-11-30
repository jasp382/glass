"""
Interoperability
"""

from __future__ import annotations

import arcpy

def table_to_table(inTable: str, outTable: str) -> str:
    """
    Copy a table to a file (``TableToTable``), e.g. Network Analyst outputs.

    Parameters
    ----------
    inTable : str
        Input.
    outTable : str
        Output.

    Returns
    -------
    str
        ``outTable``.
    """
    
    import os
    
    arcpy.TableToTable_conversion(
        in_rows=inTable,
        out_path=os.path.dirname(outTable),
        out_name=os.path.basename(outTable), 
        where_clause="", 
        field_mapping="", 
        config_keyword=""
    )
    
    return outTable


def featurecls_to_featurecls(inShp: str, outShp: str) -> None:
    """
    Copy a feature layer to a shapefile (``FeatureClassToShapefile``).

    Parameters
    ----------
    inShp : str
        Input.
    outShp : str
        Output folder.
    """
    
    arcpy.FeatureClassToShapefile_conversion(
        Input_Features=inShp,
        Output_Folder=outShp
    )


def copy_feat(inshp: str, outshp: str) -> tuple[str, str]:
    """
    Copy features (``CopyFeatures``).

    Parameters
    ----------
    inshp : str
        Input.
    outshp : str
        Output.

    Returns
    -------
    tuple
        (``outshp``, result path).
    """

    nlyr = arcpy.management.CopyFeatures(inshp, outshp)[0]

    return outshp, nlyr


"""
TIN TO RASTER
"""

def tin_to_raster(tin: str, cs: float, out: str, template: str | None = None, snap_rst: str | None = None) -> str:
    """
    Convert a TIN to a raster (``TinRaster``).

    Parameters
    ----------
    tin : str
        TIN.
    cs : float
        Cell size.
    out : str
        Output raster.
    template : str, optional
        Extent raster.
    snap_rst : str, optional
        Snap raster.

    Returns
    -------
    str
        ``out``.
    """
    if template:
        arcpy.env.extent = template
    
    if snap_rst:
        arcpy.env.snapRaster = snap_rst
    
    arcpy.ddd.TinRaster(
        tin, out, 
        data_type="FLOAT",
        method="LINEAR", 
        sample_distance=f"CELLSIZE {str(cs)}",
        z_factor="1"
    )
    
    if template:
        arcpy.env.extent = None
    
    if snap_rst:
        arcpy.env.snapRaster = None
    
    return out

