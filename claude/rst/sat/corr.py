"""
Satellite Data Correction
"""

from __future__ import annotations


def landsat_toar(iprefix: str, oprefix: str, metatxt: str, ascmd: bool = True) -> None:
    """
    Convert Landsat DN to top-of-atmosphere reflectance (``i.landsat.toar``).

    Parameters
    ----------
    iprefix : str
        Prefix of the input GRASS band rasters.
    oprefix : str
        Prefix of the output rasters.
    metatxt : str
        Landsat metadata (MTL) file.
    ascmd : bool, default True
        Run as a shell command.
    """

    if not ascmd:
        from grass.pygrass.modules import Module

        m = Module(
            'i.landsat.toar', input=iprefix,
            output=oprefix,
            metfile=metatxt, method='dos4',
            overwrite=True, run_=False, quiet=True
        )

        m()
    
    else:
        from glass.pys import execmd

        cmd = execmd((
            f"i.landsat.toar input={iprefix} "
            f"output={oprefix} metfile={metatxt} "
            "method=dos4 --overwrite --quiet"
        ))



def landsat_topocorr(dem: str, zenith: float, azimuth: float, out: str, ascmd: bool = True) -> str:
    """
    Illumination model for topographic correction (``i.topo.corr -i``).

    Parameters
    ----------
    dem : str
        Elevation GRASS raster.
    zenith : float
        Solar zenith angle.
    azimuth : float
        Solar azimuth.
    out : str
        Output GRASS raster.
    ascmd : bool, default True
        Run as a shell command.

    Returns
    -------
    str
        ``out``.
    """

    if not ascmd:
        from grass.pygrass.modules import Module

        m = Module(
            'i.topo.corr', basemap=dem, output=out,
            zenith=zenith, azimuth=azimuth,
            flags='i',
            overwrite=True, run_=False, quiet=True
        )

        m()
    
    else:
        from glass.pys import execmd

        cmd = execmd((
            f"i.topo.corr output={out} "
            f"basemap={dem} zenith={str(zenith)} "
            f"azimuth={str(azimuth)} "
            "-i --overwrite --quiet"
        ))

    return out

