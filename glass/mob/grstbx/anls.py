"""
Run network analysis tools
"""

from __future__ import annotations

from glass.pys import execmd


def netpath(network: str, fileCats: str, fromToCol: str, toFromCol: str, outResult: str,
            arcLyr: int = 1, nodeLyr: int = 2) -> str:
    """
    Shortest paths between pairs of nodes listed in a file (``v.net.path``).

    Parameters
    ----------
    network : str
        GRASS network vector.
    fileCats : str
        Text file with ``id from_cat to_cat`` per line.
    fromToCol : str
        Forward cost column.
    toFromCol : str
        Backward cost column.
    outResult : str
        Output GRASS vector.
    arcLyr : int, default 1
        Arc layer.
    nodeLyr : int, default 2
        Node layer.

    Returns
    -------
    str
        ``outResult``.
    """
    
    from grass.pygrass.modules import Module
    
    m = Module(
        "v.net.path", input=network, file=fileCats,
        output=outResult, arc_layer=arcLyr, node_layer=nodeLyr,
        arc_column=fromToCol, arc_backward_column=toFromCol,
        overwrite=True, run_=False
    )
    
    m()
    
    return outResult


def run_allpairs(rdv: str, fromto: str, tofrom: str, mtx: str, arclyr: int = 1, nodelyr: int = 2, ascmd: bool | None = None) -> str:
    """
    Shortest path costs between all pairs of nodes (``v.net.allpairs``).

    Parameters
    ----------
    rdv : str
        GRASS network vector.
    fromto : str
        Forward cost column.
    tofrom : str
        Backward cost column.
    mtx : str
        Output GRASS vector.
    arclyr : int, default 1
        Arc layer.
    nodelyr : int, default 2
        Node layer.
    ascmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``mtx``.
    """
    
    if not ascmd:
        from grass.pygrass.modules import Module
    
        m = Module(
            "v.net.allpairs", input=rdv, output=mtx,
            arc_layer=arclyr, node_layer=nodelyr, arc_column=fromto,
            arc_backward_column=tofrom, overwrite=True, run_=False
        )
    
        m()
    
    else:
        rcmd = execmd((
            f"v.net.allpairs input={rdv} output={mtx} "
            f"arc_layer={str(arclyr)} node_layer={str(nodelyr)} "
            f"arc_column={fromto} arc_backward_column={tofrom} "
            f"--overwrite --quiet"
        ))
    
    return mtx


def closest_facility(rdv: str, fromto: str, tofrom: str, res: str, arclyr: int = 1, fmlyr: int = 2, tolyr: int = 3,
                     ascmd: bool = True) -> str:
    """
    Shortest network distance from each "from" point to the nearest "to" point
    (``v.net.distance``).

    Parameters
    ----------
    rdv : str
        GRASS network vector with both point sets connected.
    fromto : str
        Forward cost column.
    tofrom : str
        Backward cost column.
    res : str
        Output GRASS vector.
    arclyr : int, default 1
        Arc layer.
    fmlyr : int, default 2
        Layer of the "from" points.
    tolyr : int, default 3
        Layer of the "to" points.
    ascmd : bool, default True
        Run as a shell command.

    Returns
    -------
    str
        ``res``.
    """

    if not ascmd:
        from grass.pygrass.modules import Module
    
        m = Module(
            "v.net.distance", input=rdv, output=res,
            arc_layer=str(arclyr), from_layer=str(fmlyr), to_layer=str(tolyr),
            arc_column=fromto, arc_backward_column=tofrom,
            overwrite=True, run_=False
        )
    
        m()
    
    else:
        rcmd = execmd((
            f"v.net.distance input={rdv} output={res} "
            f"arc_layer={str(arclyr)} from_layer={fmlyr} "
            f"to_layer={str(tolyr)} "
            f"arc_column={fromto} arc_backward_column={tofrom} "
            "--overwrite --quiet"
        ))
    
    return res

