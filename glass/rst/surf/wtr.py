"""
Watershed related tools
"""

from __future__ import annotations


def flow_accum(elevrst: str, flowacc: str, dir_rst: str | None = None, ascmd: bool | None = None) -> tuple[str, str | None]:
    """
    Flow accumulation (and optionally drainage direction) with ``r.watershed
    -sa``.

    Parameters
    ----------
    elevrst : str
        Elevation GRASS raster.
    flowacc : str
        Output accumulation raster.
    dir_rst : str, optional
        Output drainage direction raster.
    ascmd : bool, optional
        Run as a shell command.

    Returns
    -------
    tuple
        (``flowacc``, ``dir_rst``).
    """

    if ascmd:
        from glass.pys import execmd

        rcmd = execmd((
            f"r.watershed -sa elevation={elevrst} "
            f"accumulation={flowacc} "
            f"{f'drainage={dir_rst} ' if dir_rst else ''}"
            f"--overwrite --quiet"
        ))
    
    else:
        from grass.pygrass.modules import Module

        gm = Module(
            "r.watershed", elevation=elevrst,
            accumulation=flowacc, drainage=dir_rst,
            flags='sa', run_=False, quiet=True
        )

        gm()
    
    return flowacc, dir_rst


def twi(elevrst: str, twi: str, ascmd: bool | None = None) -> str:
    """
    Topographic Wetness Index (``r.watershed tci``).

    Parameters
    ----------
    elevrst : str
        Elevation GRASS raster.
    twi : str
        Output GRASS raster.
    ascmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``twi``.
    """

    if ascmd:
        from glass.pys import execmd

        rcmd = execmd((
            f"r.watershed -sa elevation={elevrst} "
            f"tci={twi} "
            f"--overwrite --quiet"
        ))
    
    else:
        from grass.pygrass.modules import Module

        gm = Module(
            "r.watershed", elevation=elevrst,
            tci=twi,
            flags='sa', run_=False, quiet=True
        )

        gm()
    
    return twi

