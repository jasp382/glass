"""
PRJ
"""

from __future__ import annotations

def get_wkt_esri(epsg: int) -> str:
    """
    ESRI WKT of an EPSG code (from spatialreference.org).

    Parameters
    ----------
    epsg : int
        EPSG code.

    Returns
    -------
    str
        WKT.
    """
    import requests
    
    URL = "https://epsg.io/{}.esriwkt".format(epsg)
    
    r = requests.get(URL)
    
    return str(r.text)

