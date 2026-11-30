"""
GRASS GIS Overlay tools
"""

from __future__ import annotations

from glass.pys import execmd


def grsunion(lyra: str, lyrb: str, oshp: str, cmd: bool | None = None) -> str:
    """
    Union of two GRASS GIS polygon vectors (``v.overlay operator=or``).

    Parameters
    ----------
    lyra : str
        Layer A.
    lyrb : str
        Layer B.
    oshp : str
        Output GRASS vector.
    cmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``oshp``.
    """

    if cmd:
        outcmd = execmd((
            f"v.overlay ainput={lyra} atype=area "
            f"binput={lyrb} btype=area "
            f"operator=or output={oshp} --overwrite --quiet"
        ))
    
    else:
        from grass.pygrass.modules import Module
        
        un = Module(
            "v.overlay", ainput=lyra, atype="area",
            binput=lyrb, btype="area", operator="or",
            output=oshp, overwrite=True, run_=False, quiet=True
        )
        
        un()

    return oshp


def grsintersection(inshp: str, intshp: str, outshp: str, cmd: bool | None = None) -> str:
    """
    Intersection of two GRASS GIS vectors (``v.overlay operator=and``).

    Parameters
    ----------
    inshp : str
        Input GRASS vector.
    intshp : str
        Intersect GRASS vector.
    outshp : str
        Output GRASS vector.
    cmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``outshp``.
    """

    if cmd:
        rcmd = execmd((
            f"v.overlay ainput={inshp} atype=area, "
            f"binput={intshp} btype=area "
            f"operator=and output={outshp} --overwrite --quiet"
        ))
    
    else:
        from grass.pygrass.modules import Module
        
        tool = Module(
            "v.overlay", ainput=inshp, atype="area",
            binput=intshp, btype="area", operator="and",
            output=outshp,  overwrite=True, run_=False, quiet=True
        )
        
        tool()
    
    return outshp


def grs_select(ashp: str, bshp: str, oshp: str, operator: str, cmd: bool = True) -> str:
    """
    Select the features of A by their spatial relation with B (``v.select``).

    Parameters
    ----------
    ashp : str
        GRASS vector A.
    bshp : str
        GRASS vector B.
    oshp : str
        Output GRASS vector.
    operator : str
        ``'overlap'`` (native) or a GEOS predicate: ``'equals'``,
        ``'disjoint'``, ``'intersects'``, ``'touches'``, ``'crosses'``,
        ``'within'``, ``'contains'``, ``'overlaps'``, ``'relate'``.
    cmd : bool, default True
        Run as a shell command.

    Returns
    -------
    str
        ``oshp``.
    """

    if cmd:
        rcmd = execmd((
            f"v.select ainput={ashp} binput={bshp} "
            f"output={oshp} operator={operator} "
            "--overwrite --quiet"
        ))

    else:
        from grass.pygrass.modules import Module

        tool = Module(
            "v.select", ainput=ashp, binput=bshp,
            output=oshp, operator=operator,
            overwrite=True, run_=False, quiet=True
        )

        tool()
    
    return oshp



def grs_erase(ishp: str, eraseshp: str, out: str, as_cmd: bool | None = None, not_tbl: bool | None = None) -> str:
    """
    Remove from a GRASS GIS vector the areas covered by another (``v.overlay
    operator=not``).

    Parameters
    ----------
    ishp : str
        Input GRASS vector.
    eraseshp : str
        Erase GRASS vector.
    out : str
        Output GRASS vector.
    as_cmd : bool, optional
        Run as a shell command.
    not_tbl : bool, optional
        Do not create an attribute table (``-t``).

    Returns
    -------
    str
        ``out``.
    """

    if not as_cmd:
        """
        Use pygrass
        """
        
        from grass.pygrass.modules import Module
        
        erase = Module(
            "v.overlay", ainput=ishp, atype="area",
            binput=eraseshp, btype="area", operator="not",
            output=out, overwrite=True, run_=False, quiet=True,
            flags='t' if not_tbl else ''
        )
    
        erase()
    
    else:
        """
        Use GRASS GIS tool via command line
        """

        istbl = "" if not not_tbl else "-t "
        
        rcmd = execmd((
            f"v.overlay ainput={ishp} atype=area "
            f"binput={eraseshp} btype=area "
            f"operator=not output={out} {istbl}"
            "--overwrite --quiet"
        ))

    return out

