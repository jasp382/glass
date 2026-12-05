"""
Neighborhood toolset
"""

from __future__ import annotations

import arcpy

from arcpy.sa import *

def focal_statistics(irst: str, orst: str, neigh_type: str, neigh_val: tuple | list, statistic: str) -> tuple[str, object]:
    """
    Focal statistics (``FocalStatistics``).

    Parameters
    ----------
    irst : str
        Input raster.
    orst : str
        Output raster.
    neigh_type : str
        'Annulus', 'Circle', 'Rectangle', 'Wedge'...
    neigh_val : tuple or list
        Neighbourhood dimensions (in cells).
    statistic : str
        MEAN, MAJORITY, MAXIMUM, MINIMUM, MEDIAN, RANGE...

    Returns
    -------
    tuple
        (output path, ``arcpy.Raster`` object).
    """

    if neigh_type == 'Annulus':
        neigh = NbrAnnulus(neigh_val[0], neigh_val[1], 'CELL')
    
    else:
        neigh = NbrRectangle(neigh_val[0], neigh_val[1], 'CELL')
    
    ofocal = FocalStatistics(irst, neigh, statistic, "NODATA")

    ofocal.save(orst)

    return orst, ofocal

