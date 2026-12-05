"""
GIS API's subpackage:

GRASS GIS Python tools for network analysis
"""

from __future__ import annotations


"""
Create and Mantain network
"""

def network_from_arcs(networkFC: str, networkOUT: str) -> str:
    """
    Build a GRASS GIS network with nodes at line intersections (``v.net
    operation=nodes``).

    Parameters
    ----------
    networkFC : str
        GRASS line vector.
    networkOUT : str
        Output GRASS network.

    Returns
    -------
    str
        ``networkOUT``.
    """
    
    from grass.pygrass.modules import Module
    
    m = Module(
        "v.net", input=networkFC, output=networkOUT,
        operation="nodes", arc_type='line',
        overwrite=True, run_=False
    )
    
    m()
    
    return networkOUT


def pnts_to_net(network: str, pntLyr: str, outNetwork: str, __threshold: float = 200, ascmd: bool | None = None) -> str:
    """
    Connect points to a GRASS GIS network (``v.net operation=connect``).

    Parameters
    ----------
    network : str
        GRASS network.
    pntLyr : str
        GRASS point vector.
    outNetwork : str
        Output GRASS network.
    __threshold : float, default 200
        Maximum connection distance.
    ascmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``outNetwork``.
    """
    
    if not ascmd:
        from grass.pygrass.modules import Module
    
        m = Module(
            "v.net", input=network, points=pntLyr, operation="connect",
            threshold=__threshold, output=outNetwork, overwrite=True, run_=False
        )
    
        m()
    
    else:
        from glass.pys import execmd
        
        rcmd = execmd((
            f"v.net input={network} points={pntLyr} operation=connect "
            f"threshold={__threshold} "
            f"output={outNetwork} --overwrite --quiet"
        ))
    
    return outNetwork

