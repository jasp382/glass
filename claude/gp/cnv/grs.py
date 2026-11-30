"""
GRASS GIS Tools
"""

from __future__ import annotations

def v_to_lines(ivec: str, ovec: str, as_cmd: bool | None = None) -> str:
    """
    Convert GRASS GIS polygons or points to lines (``v.to.lines``).

    Parameters
    ----------
    ivec : str
        Input GRASS vector.
    ovec : str
        Output GRASS vector.
    as_cmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``ovec``.
    """
    
    if not as_cmd:
        from grass.pygrass.modules import Module
        
        m = Module(
            "v.to.lines", input=ivec, output=ovec,
            overwrite=True, run_=False, quiet=True
        )
        
        m()
    
    else:
        from glass.pys import execmd
        
        rcmd = execmd((
            f"v.in.ogr input={ivec} "
            f"output={ovec} "
            "--overwrite --quiet"
        ))
    
    return ovec



def feat_vertex_to_pnt(inShp: str, outPnt: str, nodes: bool = True) -> str:
    """
    Create points at the vertices of GRASS GIS lines (``v.to.points``).

    Parameters
    ----------
    inShp : str
        Input GRASS vector.
    outPnt : str
        Output GRASS vector (layer 1: line category; layer 2: point category,
        ``lcat`` and ``along``).
    nodes : bool, default True
        Use only the nodes (``use=node``) instead of every vertex.

    Returns
    -------
    str
        ``outPnt``.
    """
    
    from grass.pygrass.modules import Module
    
    toPnt = Module(
        "v.to.points", input=inShp,
        output=outPnt,
        use="node" if nodes else "vertex",
        overwrite=True, run_=False,
        quiet=True
    )
    
    toPnt()
    
    return outPnt


def line_to_polyline(inShp: str, outShp: str, asCmd: bool | None = None) -> str:
    """
    Join connected lines into polylines (``v.build.polylines cats=same``).

    Parameters
    ----------
    inShp : str
        Input GRASS vector.
    outShp : str
        Output GRASS vector.
    asCmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``outShp``.
    """
    
    if not asCmd:
        from grass.pygrass.modules import Module
        
        m = Module(
            "v.build.polylines", input=inShp, output=outShp,
            cats='same', overwrite=True, run_=False, quiet=True
        )
        
        m()
    
    else:
        from glass.pys  import execmd
        
        rcmd = execmd((
            f"v.build.polylines input={inShp} output={outShp} cats='same' "
            "--overwrite --quiet"
        ))
    
    return outShp


def geomtype_to_geomtype(inShp: str, outShp: str, fm_type: str, to_type: str, cmd: bool | None = None) -> str:
    """
    Change the type of GRASS GIS features (``v.type``), e.g. line to boundary.

    Parameters
    ----------
    inShp : str
        Input GRASS vector.
    outShp : str
        Output GRASS vector.
    fm_type : str
        Source type.
    to_type : str
        Target type.
    cmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``outShp``.
    """
    
    if not cmd:
        from grass.pygrass.modules import Module
        
        m = Module(
            "v.type", input=inShp, output=outShp, from_type=fm_type,
            to_type=to_type, overwrite=True, run_=False, quiet=True
        )
        
        m()
    
    else:
        from glass.pys  import execmd
        
        rcmd = execmd((
            f"v.type input={inShp} output={outShp} "
            f"from_type={fm_type} to_type={to_type} "
            "--overwrite --quiet"
        ))
    
    return outShp


def boundary_to_areas(inShp: str, outShp: str, useCMD: bool | None = None) -> str:
    """
    Add centroids to closed boundaries so they become areas (``v.centroids``).

    Parameters
    ----------
    inShp : str
        Input GRASS vector.
    outShp : str
        Output GRASS vector.
    useCMD : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``outShp``.
    """
    
    if not useCMD:
        from grass.pygrass.modules import Module
        
        m = Module(
            "v.centroids", input=inShp, output=outShp,
            overwrite=True, quiet=True, run_=False
        )
        
        m()
    
    else:
        from glass.pys  import execmd
        
        rcmd = execmd((
            f"v.centroids input={inShp} output={outShp} "
            "--overwrite --quiet"
        ))
    
    return outShp

