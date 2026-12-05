"""
Raster Distance and cost
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np


def grow_distance(inrst: str, outrst: str, api: str = "pygrass") -> str:
    """
    Distance from each cell to the nearest non-null cell (``r.grow.distance``).

    Parameters
    ----------
    inrst : str
        Input GRASS raster.
    outrst : str
        Output GRASS raster.
    api : str, default "pygrass"
        ``'pygrass'`` or ``'grass'``.

    Returns
    -------
    str
        ``outrst``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """
    
    if api == 'pygrass':
        from grass.pygrass.modules import Module
    
        m = Module(
            'r.grow.distance', input=inrst, distance=outrst,
            metric='euclidean',
            overwrite=True, quiet=True, run_=False
        )
    
        m()
    
    elif api == "grass":
        from glass.pys import execmd
        
        rcmd = execmd((
            f"r.grow.distance input={inrst} "
            f"distance={outrst} metric=euclidean "
            "--overwrite --quiet"
        ))
    
    else:
        raise ValueError(f"API {api} is not available")
    
    return outrst


def rcost(cst: str, origin: str, out: str) -> str:
    """
    Accumulated cost surface from start points (``r.cost``).

    Parameters
    ----------
    cst : str
        Cost GRASS raster.
    origin : str
        GRASS vector with the start points.
    out : str
        Output GRASS raster.

    Returns
    -------
    str
        ``out``.
    """
    
    from grass.pygrass.modules import Module
    
    acum_cst = Module(
        'r.cost', input=cst, output=out, start_points=origin,
        overwrite=True, run_=False, quiet=True
    )
    
    acum_cst()
    
    return out


def dist_from_centralcell(orst: str, dmax: int, out: str) -> str:
    """
    Raster with the distance of each cell to the central cell.

    Parameters
    ----------
    orst : str
        Raster whose origin and cell size are used.
    dmax : int
        Distance from the centre to the top/left edge (sets the raster size).
    out : str
        Output raster.

    Returns
    -------
    str
        ``out``.
    """

    import math
    import numpy as np

    from glass.prop.prj import rst_epsg
    from glass.prop.rst import rst_geoprop
    from glass.wt.rst   import obj_to_rst

    # Get EPSG
    epsg = rst_epsg(orst)

    # Get Geo properties
    left, cell_x, top, cell_y = rst_geoprop(orst)

    # Get lines and columns numbers of the new raster
    ncols = (int(dmax / abs(cell_x))) * 2
    nrows = (int(dmax / abs(cell_y))) * 2

    # Get coordinates of the center cell
    irow = math.trunc(round(nrows/2, 0)) - 1
    ycenter = top + (irow + 0.5) * cell_y

    icol = math.trunc(round(ncols/2, 0)) - 1
    xcenter = left + (icol + 0.5) * cell_x

    # Generate arrays with indexes values
    # Columns Indexes
    idxcols = np.ones((nrows, ncols), np.int64)
    idxcols = np.multiply(idxcols, np.arange(0, idxcols.shape[0]))

    # Rows Indexes
    idxrows = np.transpose(idxcols)

    # Get coordinates of each cell
    coordx = np.zeros((nrows, ncols), np.float32)
    coordx = left + (idxcols + 0.5) * cell_x

    coordy = np.zeros((nrows, ncols), np.float32)
    coordy = top + (idxrows + 0.5) * cell_y

    # Get distance
    distv = np.sqrt(np.power(coordx - xcenter, 2) + \
        np.power(coordy - ycenter, 2))

    # Export new raster
    gtrans = (left, cell_x, 0,top, 0, cell_y)
    obj_to_rst(distv, out, gtrans, epsg)

    return out


def dist_from_pnt(topleft: tuple[float, float], shape: tuple[int, int], cellsize: tuple[float, float], pnt: tuple[float, float]) -> np.ndarray:
    """
    Array with the distance from each cell centre of a grid to a point.

    Parameters
    ----------
    topleft : tuple of float
        (left, top).
    shape : tuple of int
        (rows, cols).
    cellsize : tuple of float
        (x size, y size).
    pnt : tuple of float
        (x, y).

    Returns
    -------
    numpy.ndarray
        Distances.
    """

    import numpy as np

    left, top = topleft
    cell_x, cell_y = cellsize
    nrows, ncols = shape

    # Reference point
    pnt_x, pnt_y = pnt

    # Generate arrays with indexes values
    # Columns Indexes
    idxcols = np.ones((nrows, ncols), np.int64)
    idxcols = np.multiply(idxcols, np.arange(0, idxcols.shape[0]))

    # Rows Indexes
    idxrows = np.transpose(idxcols)

    # Get coordinates of each cell
    coordx = np.zeros((nrows, ncols), np.float32)
    coordx = left + (idxcols + 0.5) * cell_x

    coordy = np.zeros((nrows, ncols), np.float32)
    coordy = top + (idxrows + 0.5) * cell_y

    # Get distance
    distv = np.sqrt(np.power(coordx - pnt_x, 2) + \
        np.power(coordy - pnt_y, 2))

    return distv


def dist_fmpnt_to_rst(topleft: tuple[float, float], shape: tuple[int, int], cellsize: tuple[float, float],
                      pnt: tuple[float, float], outrst: str, oepsg: int) -> str:
    """
    Write :func:`dist_from_pnt` to a raster.

    Parameters
    ----------
    topleft : tuple of float
        (left, top).
    shape : tuple of int
        (rows, cols).
    cellsize : tuple of float
        (x size, y size).
    pnt : tuple of float
        (x, y).
    outrst : str
        Output raster.
    oepsg : int
        EPSG code.

    Returns
    -------
    str
        ``outrst``.
    """

    from glass.wt.rst import obj_to_rst

    left, top = topleft
    cell_x, cell_y = cellsize

    # Get distance matrix
    dist = dist_from_pnt(topleft, shape, cellsize, pnt)

    # Export to raster
    gtrans = (left, cell_x, 0,top, 0, cell_y)
    obj_to_rst(dist, outrst, gtrans, oepsg)

    return outrst

