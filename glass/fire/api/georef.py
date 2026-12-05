"""
Interect with GeoRef endpoints
"""

from __future__ import annotations

"""
Interect with Sun declination/ascension endpoints
"""

import requests as rq

from glass.fire.cons.rest import rest_params


def get_ptgeom(headers: dict, rgeom: bool | None = None, epsg: int | None = None) -> dict:
    """
    Map extent of the system (geographic reference).

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    rgeom : bool, optional
        Include the geometry.
    epsg : int, optional
        Output EPSG code.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    prm = rest_params()

    p, d, _p = prm["PROTOCOL"], prm["DOMAIN"], prm["PORT"]

    rg = "true" if rgeom else "false"

    url = (
        f'{p}://{d}:{_p}/georef/map-extent/?rgeom={rg}'
        f'{"" if not epsg else f"&epsg={str(epsg)}"}'
    )

    out = None

    try:
        r = rq.get(url, headers=headers)
    except:
        out = {"status" : -1}
    
    if not out:
        try:
            _r = r.json()

            out = {
                "status" : 1,
                "json" : _r,
                "http" : r.status_code
            }
        
        except:
            out = {
                "status" : 0,
                "http" : r.status_code
            }
        
    return out
