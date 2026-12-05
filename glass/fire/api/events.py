"""
Interect with Events endpoints
"""

from __future__ import annotations

import requests as rq
import json as js

from glass.fire.cons.rest import rest_params


def get_events(headers: dict, rgeom: bool | None = None, epsg: int | None = None) -> dict:
    """
    List real fire events.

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
        f'{p}://{d}:{_p}/events/real-fires/?rgeom={rg}'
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

            data = _r["data"] if r.status_code == 200 else _r

            out = {
                "status" : 1,
                "json" : data,
                "http" : r.status_code
            }
        
        except:
            out = {
                "status" : 0,
                "http" : r.status_code
            }
        
    return out


def get_fire_places(h: dict) -> dict:
    """
    List fire events that still have no place name.

    Parameters
    ----------
    h : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """


    rp = rest_params()
    p, d, _p = rp["PROTOCOL"], rp["DOMAIN"], rp["PORT"]

    url = f'{p}://{d}:{_p}/events/fires-places/'

    out = None

    try:
        r = rq.get(url, headers=h)
    except:
        out = {"status" : -1}
    
    if not out:
        try:
            _r = r.json()

            data = _r["data"] if r.status_code == 200 else _r

            out = {
                "status" : 1,
                "json"   : data,
                "http"   : r.status_code
            }
        
        except:
            out = {"status" : 0, "http" : r.status_code}
    
    return out


def up_fire(headers: dict, _id: int | str, data: dict) -> dict:
    """
    Update a fire event.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    _id : int or str
        Event id.
    data : dict
        Request body.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url = f'{p}://{d}:{_p}/event/real-fire/{_id}/'

    out = None
    
    try: 
        r = rq.put(url, headers=headers, data=js.dumps(data))
        
    except:
        out = {"status" : -1, "json" : None, "http" : None}
    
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
                "json"   : None,
                "http" :  r.status_code
            }
    
    return out

