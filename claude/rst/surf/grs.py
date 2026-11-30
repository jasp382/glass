"""
Terrain GRASS GIS tools
"""

from __future__ import annotations


from glass.pys import execmd


def slope(demRst: str, slopeRst: str, data: str | None = None, api: str = "pygrass") -> str:
    """
    Slope raster (``r.slope.aspect``).

    Parameters
    ----------
    demRst : str
        DEM GRASS raster.
    slopeRst : str
        Output GRASS raster.
    data : str, optional
        ``'degrees'`` (default) or ``'percent'``.
    api : str, default "pygrass"
        ``'pygrass'`` or ``'grass'``.

    Returns
    -------
    str
        ``slopeRst``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """

    dataf = data if data == 'percent' or data == 'degrees' else 'degrees'

    if api == "pygrass":
        from grass.pygrass.modules import Module
    
        sl = Module(
            "r.slope.aspect", elevation=demRst, slope=slopeRst,
            format=dataf,
            overwrite=True, precision="FCELL", run_=False, quiet=True
        )
    
        sl()
    
    elif api == "grass":
        rcmd = execmd((
            f"r.slope.aspect elevation={demRst} "
            f"slope={slopeRst} format={dataf} "
            f"precision=FCELL --overwrite --quiet"
        ))
    
    else:
        raise ValueError(f"API {api} is not available")
    
    return slopeRst


def aspect(dem: str, rst_aspect: str, from_north: bool | None = None, api: str = "pygrass") -> str:
    """
    Aspect raster (``r.slope.aspect``).

    Parameters
    ----------
    dem : str
        DEM GRASS raster.
    rst_aspect : str
        Output GRASS raster.
    from_north : bool, optional
        Convert to degrees clockwise from north.
    api : str, default "pygrass"
        ``'pygrass'`` or ``'grass'``.

    Returns
    -------
    str
        ``rst_aspect``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """

    aspect_tmp = rst_aspect if not from_north else rst_aspect + '_normal'
    

    if api == 'pygrass':
        from grass.pygrass.modules import Module

        m = Module(
            "r.slope.aspect", elevation=dem, aspect=aspect_tmp,
            overwrite=True, precision="FCELL", run_=False, quiet=True
        )

        m()
    
    elif api == 'grass':
        rcmd = execmd((
            f"r.slope.aspect elevation={dem} aspect={aspect_tmp} "
            f"precision=FCELL --overwrite --quiet"
        ))
    
    else:
        raise ValueError(f"API {api} is not available")
    
    if from_north:
        from glass.rst.alg import grsrstcalc

        expression = None if not from_north else (
            f"if({aspect_tmp} == 0, -1, if({aspect_tmp}"
            f" < 90, 90 - {aspect_tmp}, 450 - {aspect_tmp}))"
        )

        rrcmd = grsrstcalc(expression, rst_aspect, ascmd=True)
    
    return rst_aspect


def curvature(dem: str, profile: str, tangential: str, ascmd: bool | None = None) -> tuple[str, str]:
    """
    Profile and tangential curvature rasters (``r.slope.aspect``).

    Parameters
    ----------
    dem : str
        DEM GRASS raster.
    profile : str
        Output profile curvature.
    tangential : str
        Output tangential curvature.
    ascmd : bool, optional
        Run as a shell command.

    Returns
    -------
    tuple of str
        (``profile``, ``tangential``).
    """

    if ascmd:
        rmcd = execmd((
            f"r.slope.aspect elevation={dem} "
            f"pcurvature={profile} tcurvature="
            f"{tangential} --overwrite --quiet"
        ))
    
    else:
        from grass.pygrass.modules import Module

        m = Module(
            'r.slope.aspect', elevation=dem,
            pcurvature=profile, tcurvature=tangential,
            overwrite=True, run_=False, quiet=True
        )

        m()

    return profile, tangential



def paramscale(dem: str, size: int, out: str, ascmd: bool | None = None) -> str:
    """
    Morphometric features of a DEM (``r.param.scale method=feature``).

    Parameters
    ----------
    dem : str
        DEM GRASS raster.
    size : int
        Window size (odd).
    out : str
        Output GRASS raster.
    ascmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``out``.
    """

    if ascmd:
        res = execmd((
            f"r.param.scale input={dem} output={out} "
            f"size={str(size)} method=feature "
            "--overwrite --quiet"
        ))
    
    else:
        from grass.pygrass.modules import Module

        m = Module(
            'r.param.scale', input=dem, output=out,
            size=size, method='feature',
            overwrite=True, run_=False, quiet=True
        )

        m()
    

    return out



def geomorphon(dem: str, out: str, search: int, skip: int, flat: float, ascmd: bool | None = None) -> str:
    """
    Landform classification with geomorphons (``r.geomorphon``).

    Parameters
    ----------
    dem : str
        DEM GRASS raster.
    out : str
        Output GRASS raster (forms).
    search : int
        Outer search radius (cells).
    skip : int
        Inner skip radius (cells).
    flat : float
        Flatness threshold (degrees).
    ascmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``out``.
    """

    if ascmd:
        res = execmd((
            f"r.geomorphon elevation={dem} forms={out} "
            f"search={search} skip={skip} flat={flat} "
            "--overwrite --quiet"
        ))
    
    else:
        from grass.pygrass.modules import Module

        m = Module(
            'r.geomorphon', elevation=dem, forms=out,
            search=search, skip=skip, flat=flat,
            overwrite=True, run_=False, quiet=True
        )

        m()
    
    return out


def grs_viewshed(dem: str, obs_pnt: tuple[float, float], out_rst: str, max_dist: float | None = None,
                 obs_elv: float | None = None, targ_elv: float | None = None,
                 dirange: tuple[float, float] | None = None) -> str:
    """
    Viewshed from an observer point (``r.viewshed -b``).

    Parameters
    ----------
    dem : str
        DEM GRASS raster.
    obs_pnt : tuple of float
        (x, y) of the observer.
    out_rst : str
        Output GRASS raster (binary).
    max_dist : float, optional
        Maximum visibility distance.
    obs_elv : float, optional
        Observer height above the ground.
    targ_elv : float, optional
        Target height.
    dirange : tuple of float, optional
        Direction range (degrees from east, counter-clockwise).

    Returns
    -------
    str
        ``out_rst``.
    """
    
    from grass.pygrass.modules import Module
    
    vshd = Module(
        "r.viewshed", input=dem, output=out_rst,
        coordinates=obs_pnt,
        flags="b", overwrite=True, run_=False, quiet=True,
        max_distance=-1 if not max_dist else max_dist,
        observer_elevation=1.75 if not obs_elv else obs_elv,
        target_elevation=0 if not targ_elv else targ_elv,
        direction_range=None if not dirange else dirange
    )
    
    vshd()
    
    return out_rst

