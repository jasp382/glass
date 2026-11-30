"""
Zonal GRASS GIS tools
"""

from __future__ import annotations

from glass.pys import execmd


def region_group(in_rst: str, out_rst: str, diagonal: bool = True) -> str:
    """
    Give a unique id to each group of contiguous cells with the same value
    (``r.clump``), like ArcGIS Region Group.

    Parameters
    ----------
    in_rst : str
        Input GRASS raster.
    out_rst : str
        Output GRASS raster.
    diagonal : bool, default True
        Consider diagonal neighbours (``-d``).

    Returns
    -------
    str
        ``out_rst``.
    """
    
    from grass.pygrass.modules import Module
    
    if diagonal:
        m = Module(
            'r.clump', input=in_rst, output=out_rst, flags='d',
            overwrite=True, quiet=True, run_=False
        )
    else:
        m = Module(
            'r.clump', input=in_rst, output=out_rst,
            overwrite=True, quiet=True, run_=False
        )
    
    m()
    
    return out_rst


def grs_rst_stats_by_feat(vec: str, rst: str | list[str], ncol: str, method: str | list[str], as_cmd: bool = True) -> str:
    """
    Raster statistics for each vector feature, uploaded to the attribute table
    (``v.rast.stats``).

    Parameters
    ----------
    vec : str
        GRASS vector.
    rst : str or list of str
        GRASS raster(s).
    ncol : str
        Column prefix.
    method : str or list of str
        ``number``, ``null_cells``, ``minimum``, ``maximum``, ``range``,
        ``average``, ``stddev``, ``variance``, ``coeff_var``, ``sum``,
        ``first_quartile``, ``median``, ``third_quartile``, ``percentile``.
    as_cmd : bool, default True
        Run as a shell command.

    Returns
    -------
    str
        ``vec``.
    """

    from glass.pys import obj_to_lst

    rst    = obj_to_lst(rst)
    ncol   = obj_to_lst(ncol)
    method = obj_to_lst(method)

    if as_cmd:
        rcmd = execmd((
            f"v.rast.stats map={vec} raster={','.join(rst)} "
            f"column_prefix={','.join(ncol)} "
            f" method={','.join(method)} -c --quiet"
        ))
    
    else:
        from grass.pygrass.modules import Module

        m = Module(
            'v.rast.stats', map=vec, raster=rst, column_prefix=ncol,
            method=method, flags='c', quiet=True, run_=False
        )

        m()

    return vec


def rstatszonal(base: str, cover: str, method: str, output: str, as_cmd: bool = True) -> str:
    """
    Zonal statistics with raster zones (``r.stats.zonal``).

    Parameters
    ----------
    base : str
        GRASS raster with the zones (e.g. from ``r.clump``).
    cover : str
        GRASS raster with the values.
    method : str
        Statistic (``count``, ``average``, ``sum``...).
    output : str
        Output GRASS raster.
    as_cmd : bool, default True
        Run as a shell command.

    Returns
    -------
    str
        ``output``.
    """

    if as_cmd:
        rcmd = execmd((
            f"r.stats.zonal base={base} cover={cover} "
            f"method={method} output={output} "
            "--overwrite --quiet"
        ))

    else:
        from grass.pygrass.modules import Module

        m = Module(
            'r.stats.zonal', base=base, cover=cover,
            method=method, output=output,
            overwrite=True, quiet=True, run_=False
        )

        m()

    return output


def reclsbyarea(irst: str, orst: str, val: float, mode: str = 'greater', method: str = 'reclass',
                i_clump: bool | None = None, ascmd: bool = True) -> str:
    """
    Keep or remove raster areas by size (``r.reclass.area``).

    Parameters
    ----------
    irst : str
        Input GRASS raster.
    orst : str
        Output GRASS raster.
    val : float
        Area limit, in hectares.
    mode : str, default 'greater'
        ``'greater'`` or ``'lesser'``.
    method : str, default 'reclass'
        ``'reclass'`` or ``'rmarea'``.
    i_clump : bool, optional
        The input is already clumped (``-c``).
    ascmd : bool, default True
        Run as a shell command.

    Returns
    -------
    str
        ``orst``.
    """

    mode = 'greater' if mode == 'greater' else 'lesser'

    if ascmd:
        flags = ' -c' if i_clump else ''
        rcmd = execmd((
            f'r.reclass.area input={irst} '
            f'output={orst} mode={mode} value={str(val)} '
            f'method={method}{flags} --overwrite --quiet'
        ))
    
    else:
        from grass.pygrass.modules import Module

        m = Module(
            'r.reclass.area', input=irst,
            output=orst, mode=mode, value=val,
            method=method, overwrite=True, quiet=True,
            run_=False,
            flags='c' if i_clump else None
        )

        m()
    
    return orst

