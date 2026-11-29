"""
Properties of open GDAL raster datasets.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from osgeo import gdal


def get_nd(img: gdal.Dataset) -> int | float | None:
    """
    Return the NoData value of band 1.

    Parameters
    ----------
    img : osgeo.gdal.Dataset
        Open raster.

    Returns
    -------
    int, float or None
        NoData value, or None if not set.
    """

    band = img.GetRasterBand(1)

    return band.GetNoDataValue()


def get_cell_size(img: gdal.Dataset) -> tuple[float, float]:
    """
    Return the cell size of a raster.

    Parameters
    ----------
    img : osgeo.gdal.Dataset
        Open raster.

    Returns
    -------
    tuple of (float, float)
        ``(cell_x, cell_y)`` from the geotransform; ``cell_y`` is usually
        negative.
    """

    (tlx, x, xr, tly, yr, y) = img.GetGeoTransform()

    return x, y


def img_stats(img: gdal.Dataset, bnd: int = 1) -> dict[str, float]:
    """
    Return basic statistics of a band of an open raster (computed exactly
    by GDAL).

    Parameters
    ----------
    img : osgeo.gdal.Dataset
        Open raster.
    bnd : int, default 1
        Band number.

    Returns
    -------
    dict of {str: float}
        Keys ``'MIN'``, ``'MAX'``, ``'MEAN'``, ``'STDEV'``.

    See Also
    --------
    glass.prop.rst.rst_stats : Same from a file path.
    """

    vmin, vmax, mean, std = img.GetRasterBand(bnd).GetStatistics(True, True)

    return {'MIN': vmin, 'MAX': vmax, 'MEAN': mean, 'STDEV': std}


def rst_epsg(img: gdal.Dataset, isproj: bool | None = None) -> int | tuple[int, bool | None]:
    """
    Return the EPSG code of a raster.

    Parameters
    ----------
    img : osgeo.gdal.Dataset
        Open raster.
    isproj : bool, optional
        If True, also return whether the SRS is projected.

    Returns
    -------
    int or tuple
        EPSG code, or ``(epsg, True)`` / ``(epsg, None)`` with ``isproj``.

    Raises
    ------
    ValueError
        If the raster has no SRS.

    See Also
    --------
    glass.prop.prj.rst_epsg : Same from a file path.
    """

    from osgeo import osr

    proj = osr.SpatialReference(wkt=img.GetProjection())

    if not proj:
        raise ValueError(
            'img obj has not Spatial Reference assigned!'
        )
    
    epsg = int(str(proj.GetAttrValue('AUTHORITY', 1)))

    if not isproj:
        return epsg
    
    else:
        if proj.IsProjected():
            mod_proj = proj.GetAttrValue(str('projcs'))

            if not mod_proj:
                return epsg, None
            
            else:
                return epsg, True
        else:
            return epsg, None


def img_geoprop(rstsrc: gdal.Dataset) -> tuple[float, float, float, float]:
    """
    Return the origin and cell size of a raster.

    Parameters
    ----------
    rstsrc : osgeo.gdal.Dataset
        Open raster.

    Returns
    -------
    tuple of float
        ``(left, cell_x, top, cell_y)``.
    """
    left, cellx, z, top, c, celly = rstsrc.GetGeoTransform()

    return left, cellx, top, celly

