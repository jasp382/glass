"""
TIN Operations
"""

from __future__ import annotations

import arcpy


def create_tin(outTin: str, prj: object, inputStr: str) -> None:
    """
    Create a Delaunay TIN (3D Analyst ``CreateTin``).

    Parameters
    ----------
    outTin : str
        Output TIN.
    prj : object
        Spatial reference.
    inputStr : str
        Input features specification.
    """
    
    arcpy.ddd.CreateTin(outTin, prj, inputStr, "DELAUNAY")


def countours_to_tin(elevation: str, elvfield: str, lmt: str, prj: object, output: str, hydrology: str | None = None) -> str:
    """
    Create a TIN from contours, a soft-clip boundary and optional hydrography
    (hard lines).

    Parameters
    ----------
    elevation : str
        Contour lines.
    elvfield : str
        Elevation field.
    lmt : str
        Boundary.
    prj : object
        Spatial reference.
    output : str
        Output TIN.
    hydrology : str, optional
        Hydrographic lines.

    Returns
    -------
    str
        ``output``.
    """
    
    from glass.pys.oss    import fprop
    from glass.pys.tm import now_as_str
    from glass.esri.rd.shp import shp_to_lyr

    nstr = now_as_str(utc=True)
    
    lyr_elev  = shp_to_lyr(elevation, lyrname=f'elv_{nstr}')
    lyr_lmt   = shp_to_lyr(lmt, lyrname=f'sclip_{nstr}')
    lyr_hidro = shp_to_lyr(hydrology, lyrname=f'hyd_{nstr}') \
        if hydrology else None
    
    hydrostr = '' if not hydrology else \
        f"; {lyr_hidro[0].shape} <None> Hard_Line <None>"
    
    __inputs = (
        f"{lyr_lmt[0].name} <None> Soft_Clip <None>; "
        f"{lyr_elev[0].name} {elvfield} Mass_Points <None>"
        f"{hydrostr}"
    )
    
    create_tin(output, prj, __inputs)
    
    return output
