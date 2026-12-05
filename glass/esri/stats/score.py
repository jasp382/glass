"""
Methods to normalize variables using Arcpy
"""

from __future__ import annotations

import arcpy


def range_score(raster: str, output: str, MAX: bool = True, __template: str | None = None) -> str:
    """
    Normalise a raster to 0-1 with the range method.

    Parameters
    ----------
    raster : str
        Input raster.
    output : str
        Output raster.
    MAX : bool, default True
        Higher values stay higher (False inverts).
    __template : str, optional
        Extent raster.

    Returns
    -------
    str
        ``output``.
    """
    
    from glass.pys.oss         import fprop
    from glass.esri.rd.rst          import rst_to_lyr
    from glass.prop.rst        import rst_stats
    from glass.esri.rst.alg import rstcalc
    
    lyr = rst_to_lyr(raster)
    
    __max = rst_stats(lyr, api='arcpy')["MAX"]
    __min = rst_stats(lyr, api='arcpy')["MIN"]
    
    express = '({rst} - {_min}) / ({_max} - {_min})' if MAX else \
        '({_max} - {rst}) / ({_max} - {_min})'
    
    rstcalc(
        express.format(
            _min=str(__min), _max=str(__max),
            rst=fprop(raster, 'fn')
        ),
        output, api='arcpy'
    )
    
    return output


def maximum_score(raster: str, output: str, MAX: bool = True, __template: str | None = None) -> str:
    """
    Normalise a raster dividing by its maximum.

    Parameters
    ----------
    raster : str
        Input raster.
    output : str
        Output raster.
    MAX : bool, default True
        Higher values stay higher (False inverts).
    __template : str, optional
        Extent raster.

    Returns
    -------
    str
        ``output``.
    """
    
    from glass.pys.oss         import fprop
    from glass.esri.rd.rst     import rst_to_lyr
    from glass.prop.rst        import rst_stats
    from glass.esri.rst.alg import rstcalc
    
    lyr = rst_to_lyr(raster)
    
    __max = rst_stats(lyr, api='arcpy')["MAX"]
    
    express = '{rst} / {_max}' if MAX else '1 - ({rst} / {_max})'
    
    rstcalc(express.format(
        rst=fprop(raster, 'fn'), _max=str(__max)
    ), output, template=__template, api='arcpy')
    
    return output

