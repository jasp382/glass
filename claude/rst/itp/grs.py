"""
Raster tools - GRASS GIS

GRASS GIS Interpolation Tools
"""

from __future__ import annotations


def vidw(inShp: str, col: str, outdem: str, nrPnt: int | None = None, _power: float | None = None) -> None:
    """
    Inverse-distance-weighted interpolation of vector points (``v.surf.idw``).

    Parameters
    ----------
    inShp : str
        GRASS point vector.
    col : str
        Value column.
    outdem : str
        Output GRASS raster.
    nrPnt : int, optional
        Number of nearest points (12).
    _power : float, optional
        Distance power (2).
    """
    
    from grass.pygrass.modules import Module
    
    nrPnt  = 12 if not nrPnt else nrPnt
    _power = 2.0 if not _power else _power
    
    idw = Module(
        "v.surf.idw", input=inShp, column=col, output=outdem,
        npoints=nrPnt, power=_power,
        run_=False, quiet=True, overwrite=True
    )
    
    idw()

def ridw(inRst: str, outRst: str, numberPoints: int | None = None) -> None:
    """
    Inverse-distance-weighted interpolation of raster points (``r.surf.idw``).

    Parameters
    ----------
    inRst : str
        GRASS raster with the data cells.
    outRst : str
        Output GRASS raster.
    numberPoints : int, optional
        Number of nearest points (12).
    """
    
    from grass.pygrass.modules import Module
    
    numberPoints = 12 if not numberPoints else numberPoints
    
    idw = Module(
        'r.surf.idw', input=inRst, output=outRst, npoints=numberPoints,
        run_=False, quiet=True, overwrite=True
    )
    
    idw()


def bspline(inPnt: str, attrCol: str, rstOutput: str, lyrN: int = 1, asCMD: bool | None = None, mway: str = "bilinear") -> str:
    """
    Bilinear/bicubic spline interpolation with Tykhonov regularisation
    (``v.surf.bspline``).

    Parameters
    ----------
    inPnt : str
        GRASS point vector.
    attrCol : str
        Value column.
    rstOutput : str
        Output GRASS raster.
    lyrN : int, default 1
        Layer.
    asCMD : bool, optional
        Run as a shell command.
    mway : str, default "bilinear"
        ``'bilinear'`` or ``'bicubic'``.

    Returns
    -------
    str
        ``rstOutput``.
    """
    
    # Methods Available: bilinear; bicubic
    
    if not asCMD:
        from grass.pygrass.modules import Module
        
        t = Module(
            "v.surf.bspline", input=inPnt, layer=lyrN, column=attrCol,
            raster_output=rstOutput, method=mway, overwrite=True,
            quiet=True, run_=False
        )
        
        t()
    
    else:
        from glass.pys import execmd
        
        tcmd = (
            f"v.surf.bspline input={inPnt} layer={lyrN} column={attrCol} "
            f"raster_output={rstOutput} method={mway} "
            "--overwrite --quiet"
        )
        
        rcmd = execmd(tcmd)
    
    return rstOutput

def surfrst(inPnt: str, attrCol: str, output: str, lyrN: int = 1, ascmd: bool | None = None) -> str:
    """
    Regularised spline with tension interpolation (``v.surf.rst``).

    Parameters
    ----------
    inPnt : str
        GRASS point vector.
    attrCol : str
        Value column.
    output : str
        Output GRASS raster.
    lyrN : int, default 1
        Layer.
    ascmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``output``.
    """
    
    if not ascmd:
        from grass.pygrass.modules import Module
        
        t = Module(
            "v.surf.rst", input=inPnt, layer=lyrN, zcolumn=attrCol,
            elevation=output, overwrite=True, quiet=True, run_=False
        )
        
        t()
    
    else:
        from glass.pys import execmd

        tcmd = (
            f"v.surf.rst input={inPnt} layer={lyrN} zcolumn={attrCol} "
            f"elevation={output} --overwrite --quiet"
        )
        
        rcmd = execmd(tcmd)
    
    return output


def surfcontour(inContour: str, outDEM: str, ascmd: bool | None = None) -> str:
    """
    Elevation surface from rasterised contours (``r.surf.contour``).

    Parameters
    ----------
    inContour : str
        GRASS raster with contour values.
    outDEM : str
        Output GRASS raster.
    ascmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``outDEM``.
    """
    
    if not ascmd:
        from grass.pygrass.modules import Module
        
        t = Module(
            "r.surf.contour", input=inContour, output=outDEM,
            run_=False, quiet=True, overwrite=True
        )
        
        t()
    
    else:
        from glass.pys import execmd
        
        tcmd = f"r.surf.contour input={inContour} output={outDEM}"
        
        rcmd = execmd(tcmd)
    
    return outDEM

