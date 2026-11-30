"""
Execute statistic analysis using GDAL Library
"""

from __future__ import annotations


def pearson_correlation(x: str, y: str) -> float:
    """
    Pearson correlation between the cells of two rasters. Both must have the
    same shape; NoData cells are removed, so they must also coincide.

    Parameters
    ----------
    x : str
        First raster.
    y : str
        Second raster.

    Returns
    -------
    float
        Correlation coefficient.
    """
    
    import numpy
    from glass.rd.rst import rst_to_array
    
    vx = rst_to_array(x, flatten=True, with_nodata=False)
    vy = rst_to_array(y, flatten=True, with_nodata=False)
    
    
    cof = numpy.corrcoef(vx, vy)[0, 1]
    
    return cof


def speraman_correlation(x: str, y: str) -> float:
    """
    Spearman rank correlation between the cells of two rasters (same conditions
    as :func:`pearson_correlation`).

    Parameters
    ----------
    x : str
        First raster.
    y : str
        Second raster.

    Returns
    -------
    float
        Correlation coefficient.
    """
    
    from scipy         import stats
    from glass.rd.rst import rst_to_array
    
    vx = rst_to_array(x, flatten=True, with_nodata=False)
    vy = rst_to_array(y, flatten=True, with_nodata=False)
    
    coef = stats.spearmanr(vx, vy, axis=0)
    
    return coef[0]

