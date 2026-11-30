"""
Get Raster properties
"""

from __future__ import annotations

import arcpy
import os

def rst_geoprop(raster: str) -> tuple[object, float]:
    """
    Lower-left corner and cell size of a raster.

    Parameters
    ----------
    raster : str
        Raster.

    Returns
    -------
    tuple
        (``arcpy.Point`` lower-left, cell size).
    """

    irst = arcpy.Raster(raster)

    lwleft = arcpy.Point(irst.extent.XMin, irst.extent.YMin)

    csize = irst.meanCellWidth

    return lwleft, csize


def checkIfRstIsLayer(obj: object) -> bool | None:
    """
    Whether an object is a raster layer.

    Parameters
    ----------
    obj : object
        Object.

    Returns
    -------
    bool or None
        True if it is a raster layer.
    """
    
    dataType = arcpy.Describe(obj)
    
    return True if dataType == 'RasterLayer' else None


def rst_ext(rst: str) -> list[float]:
    """
    Extent of a raster (``GetRasterProperties``).

    Parameters
    ----------
    rst : str
        Raster.

    Returns
    -------
    list of float
        [left, right, bottom, top].
    """
    
    extent = ["LEFT", "RIGHT", "BOTTOM", "TOP"]
    
    for i in range(len(extent)):
        v = arcpy.GetRasterProperties_management(
            rst, extent[i]
        )
            
        extent[i] = float(str(v).replace(',', '.'))
    
    return extent

def rst_ext2(rst: str) -> list[float]:
    """
    Extent of a raster (``Describe``).

    Parameters
    ----------
    rst : str
        Raster.

    Returns
    -------
    list of float
        [left, right, bottom, top].
    """
    
    describe = arcpy.Describe(rst)
        
    extent = [
        describe.extent.XMin, describe.extent.XMax,
        describe.extent.YMin, describe.extent.YMax
    ]
    
    return extent


def get_cellsize(rst: str | list[str], xy: bool = False, bnd: str | None = None) -> object:
    """
    Cell size of a raster, a list of rasters or the rasters of a folder.

    Parameters
    ----------
    rst : str or list of str
        Raster, list or folder.
    xy : bool, default False
        Return (x, y) sizes.
    bnd : str, optional
        Band.

    Returns
    -------
    object
        Cell size, (x, y), or a raster -> cell size dict.

    Raises
    ------
    ValueError
        If the path is invalid.
    """
    
    from glass.esri.rd.rst import rst_to_lyr
    from glass.esri.prop.rst import checkIfRstIsLayer
    
    def _get_cell_arc(_r):
        # Check if r is a Raster Layer
        isRaster = checkIfRstIsLayer(_r)
            
        lyr = rst_to_lyr(_r) if not isRaster else _r
            
        cellsizeX = arcpy.GetRasterProperties_management(
            lyr, "CELLSIZEX", "" if not bnd else bnd
        )
                
        cellsizeY = arcpy.GetRasterProperties_management(
            lyr, "CELLSIZEY", "" if not bnd else bnd
        )
            
        if xy:
            if str(cellsizeY) != str(cellsizeX):
                raise ValueError((
                    'Cellsize is not the same in both dimensions (x, y)'
                ))
            
            else:
                return int(str(cellsizeX))
            
        else:
            return int(str(cellsizeX)), int(str(cellsizeY))
    
    def get_cellsize2(rst):
        describe = arcpy.Describe(rst)
    
        return describe.MeanCellWidth, describe.MeanCellHeight
    
    def _loop(files):
        return {f : _get_cell_arc(f) for f in files}
    
    if os.path.exists(rst):
        if os.path.isfile(rst):
            CELLSIZE = _get_cell_arc(rst)
            
            return CELLSIZE
    
        elif os.path.isdir(rst):
            from glass.pys.oss import lst_ff
        
            rsts = lst_ff(rst)
        
            return _loop(rsts)
    
        else:
            raise ValueError('The path exists but is not a file or dir')
    else:
        if type(rst) == list:
            return _loop(rst)
        
        else:
            raise ValueError((
                'Invalid object rst. Please insert a path to a raster, '
                'a path to a directory with rasters or a list with '
                'rasters path.'
            ))


def get_nodata(rst: str) -> int | float | None:
    """
    NoData value of a raster.

    Parameters
    ----------
    rst : str
        Raster.

    Returns
    -------
    int, float or None
        NoData.
    """
    
    desc = arcpy.Describe(rst)
    
    ndVal = desc.noDataValue
    
    return ndVal


"""
Cells Positions and Values
"""

def get_cell_value(rst: str, x: float, y: float, xmin: float, ymin: float, cellwidth: float, cellheight: float) -> object:
    """
    Value of the cell at a location.

    Parameters
    ----------
    rst : str
        Raster.
    x : float
        X.
    y : float
        Y.
    xmin : float
        Raster left.
    ymin : float
        Raster bottom.
    cellwidth : float
        Cell width.
    cellheight : float
        Cell height.

    Returns
    -------
    object
        Cell value.
    """
    
    import arcpy
    
    px = int((x - xmin) / cellwidth)
    py = int((y - ymin) / cellheight)
    
    val = arcpy.RasterToNumPyArray(rst, ncols=py, nrows=px)
    
    return val

