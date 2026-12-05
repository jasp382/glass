"""
ArcGIS Tools from Spatial Analyst Tools > Hidrology
"""

from __future__ import annotations

import arcpy


def fill(mdt: str, output: str, template: str | None = None) -> str:
    """
    Fill sinks of a DEM (``Fill``).

    Parameters
    ----------
    mdt : str
        DEM.
    output : str
        Output raster.
    template : str, optional
        Extent raster.

    Returns
    -------
    str
        output.
    """
    if template:
        tempEnvironment0 = arcpy.env.extent
        arcpy.env.extent = template
    
    arcpy.gp.Fill_sa(mdt, output, "")
    
    if template:
        arcpy.env.extent = tempEnvironment0
    
    return output


def flow_direction(mdt: str, output: str) -> tuple[str, object]:
    """
    D8 flow direction (``FlowDirection``).

    Parameters
    ----------
    mdt : str
        DEM (filled).
    output : str
        Output raster.

    Returns
    -------
    tuple
        (output path, ``arcpy.Raster`` object).
    """

    from arcpy.sa import FlowDirection

    arcpy.env.extent = mdt
    arcpy.env.snapRaster = mdt

    odir = FlowDirection(mdt, "NORMAL", "", "D8")

    odir.save(output)
    
    arcpy.env.extent = None
    arcpy.env.snapRaster = None
    
    return output, odir


def flow_accumulation(direction: str, output: str) -> tuple[str, object]:
    """
    Flow accumulation (``FlowAccumulation``).

    Parameters
    ----------
    direction : str
        Flow direction raster.
    output : str
        Output raster.

    Returns
    -------
    tuple
        (output path, ``arcpy.Raster`` object).
    """

    from arcpy.sa import FlowAccumulation

    arcpy.env.extent = direction
    arcpy.env.snapRaster = direction

    acc = FlowAccumulation(direction, "", "FLOAT", "D8")

    acc.save(output)
    
    return output, acc


def stream_to_feature(hydro: str, direction: str, output: str) -> str:
    """
    Convert a stream raster to lines (``StreamToFeature``).

    Parameters
    ----------
    hydro : str
        Stream raster.
    direction : str
        Flow direction raster.
    output : str
        Output feature class.

    Returns
    -------
    str
        output.
    """
    arcpy.gp.StreamToFeature_sa(hydro, direction, output,
                                "SIMPLIFY")
    
    return output

