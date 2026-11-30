"""
Something to raster using ArcGIS tools
"""

from __future__ import annotations

import arcpy


"""
Shape To Raster
"""

def shp_to_rst(shp: str, incol: str, csize: float, orst: str, template: str | None = None, snap: str | None = None) -> tuple[str, object]:
    """
    Rasterise polygons or lines (``PolygonToRaster``/``PolylineToRaster``).

    Parameters
    ----------
    shp : str
        Input features.
    incol : str
        Value field.
    csize : float
        Cell size.
    orst : str
        Output raster.
    template : str, optional
        Extent raster.
    snap : str, optional
        Snap raster.

    Returns
    -------
    tuple
        (``orst``, ArcPy result).

    Raises
    ------
    ValueError
        If the geometry is not polygon or line.
    """
    
    if template:
        tempEnvironment0 = arcpy.env.extent
        arcpy.env.extent = template
        
    if snap:
        tempSnap = arcpy.env.snapRaster
        arcpy.env.snapRaster = snap
        
    obj_describe = arcpy.Describe(shp)
    geom = obj_describe.ShapeType
        
    if geom == 'Polygon':
        rstlyr = arcpy.conversion.PolygonToRaster(
            shp, incol, orst,
            "CELL_CENTER", cellsize=csize
        )
        
    elif geom == 'Polyline':
        rstlyr = arcpy.conversion.PolylineToRaster(
            shp, incol, orst, "MAXIMUM_LENGTH",
            "NONE", csize
        )
    
    else:
        raise ValueError("Invalid Geometry")
        
    if template:
        arcpy.env.extent = tempEnvironment0
        
    if snap:
        arcpy.env.snapRaster = tempSnap
    

    return orst, rstlyr

