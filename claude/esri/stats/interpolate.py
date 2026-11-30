"""
More complex Interpolation methods for ArcGIS
"""

from __future__ import annotations

import arcpy

def TIN_nodata_interpolation(inRst: str, boundary: str, prj: object, cellsize: float, outRst: str, workspace: str | None = None,
                             template: str | None = None) -> str:
    """
    Fill the NoData cells of a raster by interpolating through a TIN of its data
    cells.

    Parameters
    ----------
    inRst : str
        Raster.
    boundary : str
        Boundary.
    prj : object
        Spatial reference.
    cellsize : float
        Cell size.
    outRst : str
        Output raster.
    workspace : str, optional
        Working folder.
    template : str, optional
        Extent raster.

    Returns
    -------
    str
        ``outRst``.
    """
    
    import os
    from glass.pys.oss         import fprop
    from glass.esri.rd.rst     import rst_to_lyr
    from glass.esri.rd.shp     import shp_to_lyr
    from glass.esri.toshp      import rst_to_pnt
    from glass.esri.ddd.tin import create_tin
    from glass.esri.it import tin_to_raster
    
    workspace = workspace if workspace else \
        os.path.dirname(outRst)

    rstname = fprop(inRst, 'fn')
    
    # Convert Input Raster to a Point Feature Class
    rstLyr = rst_to_lyr(inRst)
    pntRst = rst_to_pnt(rstLyr, os.path.join(
        workspace, f" {rstname}.shp"))
    
    # Create TIN
    pntrstLyr = shp_to_lyr(  pntRst)
    lmtLyr    = shp_to_lyr(boundary)
    
    tinInputs = (
        '{bound} <None> Soft_Clip <None>;'
        '{rst_pnt} GRID_CODE Mass_Points <None>'
    )
    
    tinOutput = os.path.join(workspace, f'tin_{rstname}')
    
    create_tin(tinOutput, prj, tinInputs)
    
    return tin_to_raster(tinOutput, cellsize, outRst, template=template)

