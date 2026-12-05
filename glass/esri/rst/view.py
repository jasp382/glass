# -*- coding: utf-8 -*-
from __future__ import unicode_literals

"""
Visibility things
"""


def generalize_obs_points(rst: str, ref_cellsize: float, output: str, workspace: str | None = None) -> str:
    """
    Reduce the number of observer cells of a raster to one per cell of a coarser
    fishnet (to speed up viewsheds).

    Parameters
    ----------
    rst : str
        Raster where each data cell is an observer.
    ref_cellsize : float
        Cell size of the fishnet.
    output : str
        Output points.
    workspace : str, optional
        Working folder.

    Returns
    -------
    str
        Output points.

    Raises
    ------
    ValueError
        If the raster cell size is not smaller than ``ref_cellsize``.
    """
    
    import os
    from glass.esri.dp.cg    import feat_to_pnt
    from glass.esri.gp.ovl      import erase
    from glass.esri.sample   import fishnet
    from glass.pys.oss       import fprop, mkdir
    from glass.prop.rst      import get_cellsize
    from glass.dtt.rst.toshp import rst_to_polyg
    
    # 0 - Check cellsize, raster cellsize should be lower than refCellsize
    CELLSIZE = get_cellsize(rst, xy=True, bnd=None, gisApi='arcpy')
    
    if CELLSIZE >= ref_cellsize:
        raise ValueError((
            f"{rst} cellsize is not lower than ref_cellsize"
        ))
    
    wTmp = workspace if workspace else mkdir(
        os.path.join(os.path.dirname(output), 'tmp'),
        overwrite=True
    )
    
    BASENAME = fprop(rst, 'fn')
    
    # Change cellsize to REF_CELLSIZE
    # 1) Create fishnet with REF_CELLSIZE
    fishNet = fishnet(
        os.path.join(wTmp, f"fish_{BASENAME}.shp"),
        rst, cellWidth=ref_cellsize, cellHeight=ref_cellsize   
    )
    
    # 2) Erase areas with NoData values
    # - Raster to shp
    cls_intPolygon = rst_to_polyg(
        rst, os.path.join(wTmp, f'clsint_{BASENAME}.shp'),
        api='arcpy'
    )
    
    # - Erase areas of the fishnet that agrees with nodata values in the raster
    tmpErase = erase(
        fishNet, cls_intPolygon,
        os.path.join(wTmp, f'nozones_{BASENAME}.shp')
    ); trueErase = erase(
        fishNet, tmpErase,
        os.path.join(wTmp, f'fishint_{BASENAME}.shp')
    )
    
    # 3) Convert erased fishnet to points
    genObs = feat_to_pnt(trueErase, output, pnt_position="INSIDE")
    
    return genObs


def generalize_obs_points_forFolder(FolderRst: str, refCell: float, outFolder: str) -> str:
    """
    Run :func:`generalize_obs_points` for every raster of a folder.

    Parameters
    ----------
    FolderRst : str
        Raster folder.
    refCell : float
        Fishnet cell size.
    outFolder : str
        Output folder.

    Returns
    -------
    str
        ``outFolder``.
    """
    
    import arcpy
    import os
    from glass.pys.oss  import fprop
    from glass.pys.oss  import mkdir
    from glass.prop.rst import rst_unique
    
    arcpy.env.workspace = FolderRst
    
    rasters = arcpy.ListRasters()
    
    wTmp = mkdir(os.path.join(outFolder, 'tmp'))
    
    for r in rasters:
        # Check if raster has data
        val = rst_unique(r, gisApi='arcpy')
        if not len(val):
            continue
        
        # Generate observer points
        generalize_obs_points(r, refCell, os.path.join(
            outFolder, f"{fprop(r, 'fn')}.shp"
        ), workspace=wTmp)
    
    return outFolder
