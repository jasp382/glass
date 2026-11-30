"""
Distance tools
"""

from __future__ import annotations

import arcpy


def euclidean_distance(shpRst: str, cellsize: float, outRst: str, template: str | None = None,
                       boundary: str | None = None, snap: str | None = None) -> str:
    """
    Euclidean distance to features or raster cells (``EucDistance``).

    Parameters
    ----------
    shpRst : str
        Source features or raster.
    cellsize : float
        Cell size.
    outRst : str
        Output raster.
    template : str, optional
        Extent raster.
    boundary : str, optional
        Unused.
    snap : str, optional
        Snap raster.

    Returns
    -------
    str
        ``outRst``.

    Raises
    ------
    ValueError
        If the input format is not supported.
    """
    
    import os
    from arcpy.sa import EucDistance
    
    from glass.pys.tm import now_as_str
    from glass.pys.oss import fprop
    
    #arcpy.CheckOutExtension('Spatial')
    
    from glass.prop.df import vector_formats, raster_formats
    from glass.esri.rd.rst  import rst_to_lyr
    from glass.esri.rd.shp  import shp_to_lyr

    fp = fprop(outRst, ['fn', 'ff'])
    fn, ff = fp['filename'], fp['fileformat']
    
    path_to_output = outRst if not boundary else os.path.join(
        os.path.dirname(outRst), f'{fn}_ext{ff}'
    )
    
    inputFormat = os.path.splitext(shpRst)[1]
    if inputFormat in vector_formats():
        inLyr = shp_to_lyr(shpRst, lyrname=f'ilyr_{now_as_str(utc=True)}')
    
    elif inputFormat in raster_formats():
        inLyr = rst_to_lyr(shpRst, lyrname=f'ilyr_{now_as_str(utc=True)}')
    
    else:
        raise ValueError(
            'Could not identify if shpRst is a feature class or a raster'
        )
    
    if template:
        arcpy.env.extent = template
    
    if snap:
        arcpy.env.snapRaster = snap
    
    outEucDistance = EucDistance(inLyr, "", cellsize, "")
    outEucDistance.save(path_to_output)
    
    if boundary:
        from glass.esri.rst.ovl import clip_rst
        
        clipLyr = shp_to_lyr(boundary, lyrname=now_as_str(utc=True))
        
        clip_rst(
            path_to_output, clipLyr, outRst,
            template=template, snap=snap)
    
    if template:
        arcpy.env.extent = None
    
    if snap:
        arcpy.env.snapRaster = None
    
    return outRst


def euclidean_dist_for_multiple_extent(inFeatRst: str, FolderextentShp: str, cellsize: float, outFolder: str,
                                       snapRst: str | None = None, outputFormat: str = '.tif') -> None:
    """
    Euclidean distance computed once for the extent of each feature class of a
    folder.

    Parameters
    ----------
    inFeatRst : str
        Source features or raster.
    FolderextentShp : str
        Folder with extent feature classes.
    cellsize : float
        Cell size.
    outFolder : str
        Output folder.
    snapRst : str, optional
        Snap raster.
    outputFormat : str, default '.tif'
        Output extension.
    """
    
    import arcpy
    import os
    
    arcpy.env.workspace = FolderextentShp
    
    featClasses = arcpy.ListFeatureClasses()
    
    outputFormat = outputFormat if outputFormat[0] == '.' else \
        '.' + outputFormat
    
    for fc in featClasses:
        euclidean_distance(
            inFeatRst, cellsize,
            os.path.join(outFolder, 'dist_{}{}'.format(
                os.path.splitext(os.path.basename(fc))[0], outputFormat
            )),
            template=fc,
            snap=snapRst,
            boundary=os.path.join(FolderextentShp, fc)
        )


def cost_distance(supCst: str, pntOrigins: str, output: str, template: str | None = None) -> str:
    """
    Accumulated cost distance from origins (``CostDistance``).

    Parameters
    ----------
    supCst : str
        Cost raster.
    pntOrigins : str
        Origin features.
    output : str
        Output raster.
    template : str, optional
        Extent raster.

    Returns
    -------
    str
        ``output``.
    """
    
    if template:
        tempEnvironment0 = arcpy.env.extent
        arcpy.env.extent = superficie_cst
    
    arcpy.gp.CostDistance_sa(supCst, pntOrigins, output, "", "")
    
    if template:
        arcpy.env.extent = tempEnvironment0
    
    return output

