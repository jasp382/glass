"""
Subset of Matrixes
"""

from __future__ import annotations

def clip_rst(raster: str, clipshp: str, outrst: str, nodataValue: int | float | None = None, api: str = 'gdal') -> str:
    """
    Clip a raster by a polygon (``gdalwarp -cutline``) or by the region
    (``r.clip``).

    Parameters
    ----------
    raster : str
        Raster file or GRASS raster.
    clipshp : str
        Clip polygon file (``gdal``).
    outrst : str
        Output.
    nodataValue : int or float, optional
        Output NoData (``gdal``).
    api : str, default 'gdal'
        ``'gdal'``, ``'pygrass'`` or ``'grass'``.

    Returns
    -------
    str
        ``outrst``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """
    
    if api == 'gdal':
        from glass.pys     import execmd
        from glass.prop.df import drv_name

        nd = f"-dstnodata {str(nodataValue)}" if \
            nodataValue else ""
        
        outcmd = execmd((
            f"gdalwarp {nd}-cutline {clipshp} -crop_to_cutline "
            f"-of {drv_name(outrst)} {raster} -overwrite {outrst}"
        ))
    
    elif api == 'pygrass':
        from grass.pygrass.modules import Module
        
        m = Module(
            'r.clip', input=raster, output=outrst,
            overwrite=True, run_=False, quiet=True
        )
        
        m()
    
    elif api == 'grass':
        from glass.pys import execmd
        
        rcmd = execmd((
            f'r.clip input={raster} output={outrst} '
            '--overwrite --quiet'
        ))
    
    else:
        raise ValueError(f'API {api} is not available')
    
    return outrst


def grscliprst(in_rst: str, clip_ext: str, outrst: str) -> str:
    """
    Clip a raster by the extent and data of another raster (used as GRASS region
    and mask).

    Parameters
    ----------
    in_rst : str
        Input raster.
    clip_ext : str
        Clip raster.
    outrst : str
        Output raster.

    Returns
    -------
    str
        ``outrst``.

    Raises
    ------
    ValueError
        If the EPSG code of ``in_rst`` cannot be found.
    """

    import os
    from glass.pys.oss    import fprop
    from glass.wenv.grs import grass_session
    from glass.wenv.grs import rst_to_region
    from glass.prop.prj import get_epsg

    # Get EPSG From Raster
    EPSG = get_epsg(in_rst)

    if not EPSG:
        raise ValueError(
            f'Cannot get EPSG code of Extent Template File ({in_rst})'
        )

    workspace = os.path.dirname(outrst)
    loc = 'loc_' + fprop(outrst, 'fn')

    # Create GRASS GIS Session
    gbase = grass_session(workspace, loc=loc, srs=EPSG)

    # GRASS GIS modules
    from glass.it.rst import rst_to_grs, grs_to_rst, grs_to_mask

    # Add data to GRASS GIS
    rst = rst_to_grs(in_rst, fprop(in_rst, 'fn'), as_cmd=True)
    clip = rst_to_grs(clip_ext, fprop(clip_ext, 'fn'), as_cmd=True)

    # Set New region
    rst_to_region(clip)

    # Set Mask
    grs_to_mask(clip)

    # Export result
    return grs_to_rst(rst, outrst)

