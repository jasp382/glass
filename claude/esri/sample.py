"""
Sampling ArcGIS tools
"""

from __future__ import annotations

import arcpy
import os


def ag_split_rst_randomly(inrst: str, proportion: float, random_rst: str, other_rst: str, min_sample: int | None = None) -> tuple[str, str]:
    """
    Split the cells of a raster randomly into two rasters.

    Parameters
    ----------
    inrst : str
        Input raster.
    proportion : float
        Proportion of cells in ``random_rst``.
    random_rst : str
        Output with the selected cells.
    other_rst : str
        Output with the other cells.
    min_sample : int, optional
        Minimum selected cells per class.

    Returns
    -------
    tuple of str
        (``random_rst``, ``other_rst``).
    """

    from glass.esri.rd.rst import ag_rst_to_refarray
    from glass.esri.prop.rst import rst_geoprop
    from glass.pys.sampling import split_binparray_randomly
    from glass.esri.wt import obj_to_rst

    # Get raster geoproperties
    lfeft, csize = rst_geoprop(inrst)

    # Read raster
    rnum, nd, rshp = ag_rst_to_refarray(inrst, rshp='flatten', rmnd=None)

    # Select cells randomly
    sel, nsel = split_binparray_randomly(
        rnum, nd, rshp, proportion, min_sample=min_sample
    )

    obj_to_rst(sel, random_rst, lfeft, csize, nd)
    obj_to_rst(nsel, other_rst, lfeft, csize, nd)

    return random_rst, other_rst


def rnd_points(rndPntShp: str, NPoints: int, whereShp: str, distTolerance: str | float | None = None) -> str:
    """
    Random points inside some features (``CreateRandomPoints``).

    Parameters
    ----------
    rndPntShp : str
        Output.
    NPoints : int
        Number of points.
    whereShp : str
        Constraining features.
    distTolerance : str or float, optional
        Minimum distance between points.

    Returns
    -------
    str
        ``rndPntShp``.
    """
    
    import os
    from glass.pys.oss import fprop
    
    distT = "" if not distTolerance else f"{distTolerance} Meters"
    
    arcpy.CreateRandomPoints_management(
        os.path.dirname(rndPntShp),
        fprop(rndPntShp, 'fn'), whereShp,
        "", NPoints, distT, "POINT", "0"
    )
    
    return rndPntShp


def rnd_points_with_dist_from_points(otherPnt: str, rndPnt: str, NPnt: int, distFromOtherPnt: float, boundary: str,
                                     distRndTolerance: float | None = None) -> str:
    """
    Random points inside a boundary at least some distance from other points.

    Parameters
    ----------
    otherPnt : str
        Points to keep away from.
    rndPnt : str
        Output.
    NPnt : int
        Number of points.
    distFromOtherPnt : float
        Minimum distance to ``otherPnt``.
    boundary : str
        Boundary.
    distRndTolerance : float, optional
        Minimum distance between random points.

    Returns
    -------
    str
        ``rndPnt``.
    """
    
    from glass.pys.oss import fprop
    from glass.esri.gp.ovl import erase
    #from gesri.gp.prox import _buffer
    
    WORKSPACE = os.path.dirname(rndPnt)
    
    # Create Buffer
    bfShp = _buffer(
        otherPnt, distFromOtherPnt, os.path.join(
            WORKSPACE,
            f"{fprop(otherPnt, 'fn')}_buffer.shp"
        ),
        dissolve="ALL", api='arcpy'
    )
    
    # Erase Boundary deleting areas where we want no points
    erased = erase(
        boundary, bfShp, 
        os.path.join(
            WORKSPACE,
            f"{fprop(boundary, 'fn')}_erase.shp"
        )
    )
    
    # Create Random Points
    return rnd_points(
        rndPnt, NPnt, erased,
        distTolerance=distRndTolerance
    )


def fishnet(output: str, templateExtent: str, geomType: str = 'POLYGON', numRows: int | None = None, numColumns: int | None = None,
            cellWidth: float | None = None, cellHeight: float | None = None, labeling: str = "NO_LABELS") -> str:
    """
    Create a fishnet over the extent of a feature class or raster
    (``CreateFishnet``).

    Parameters
    ----------
    output : str
        Output.
    templateExtent : str
        Feature class or raster with the extent.
    geomType : str, default 'POLYGON'
        ``'POLYGON'`` or ``'POLYLINE'``.
    numRows : int, optional
        Rows.
    numColumns : int, optional
        Columns.
    cellWidth : float, optional
        Cell width.
    cellHeight : float, optional
        Cell height.
    labeling : str, default "NO_LABELS"
        ``'LABELS'`` creates label points.

    Returns
    -------
    str
        ``output``.

    Raises
    ------
    ValueError
        If the template format is not recognised.
    """
    
    from glass.esri.prop.rst import rst_ext
    from glass.esri.prop.feat import get_ext
    from glass.prop.df  import vector_formats, raster_formats
    from glass.pys.oss  import fprop
    
    templateFormat = fprop(templateExtent, 'ff')
    
    if templateFormat in vector_formats():
        xmin, xmax, ymin, ymax = get_ext(templateExtent)
    elif templateFormat in raster_formats():
        xmin, xmax, ymin, ymax = rst_ext(templateExtent)
    
    else:
        raise ValueError(('Could not identify if observerDataset '
                          'is a raster or a feature class'))
    
    arcpy.CreateFishnet_management(
        out_feature_class=output,
        origin_coord=' '.join([str(xmin), str(ymin)]),
        y_axis_coord=' '.join([str(xmin), str(ymin + 10.0)]),
        cell_width=cellWidth, 
        cell_height=cellHeight, 
        number_rows=numRows, 
        number_columns=numColumns,
        labels=labeling, 
        template=templateExtent, 
        geometry_type=geomType
    )
    
    return output

