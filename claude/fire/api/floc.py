"""
Fire location identification endpoints
"""

from __future__ import annotations


import requests as rq
import json as js

from glass.fire.cons.rest import rest_params


def get_floc(h: dict, step: int | None = None, ictb: bool | None = None, geom: bool | None = None,
             ext: bool | None = None, epsg: int | None = None) -> dict:
    """
    List fire locations identified by the system.

    Parameters
    ----------
    h : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    step : int, optional
        Processing step.
    ictb : bool, optional
        Include the related contributions.
    geom : bool, optional
        Include the geometry.
    ext : bool, optional
        Include the extent.
    epsg : int, optional
        Output EPSG code.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    rp = rest_params()
    p, d, _p = rp["PROTOCOL"], rp["DOMAIN"], rp["PORT"]

    show_ctb = "true" if ictb == True else "false" \
        if ictb == False else "false"
    
    url, out = (
        f'{p}://{d}:{_p}/floc/fireloc/?'
        f'geom={"false" if not geom else "true"}&'
        f'extent={"false" if not ext else "true"}&'
        f'contribs={show_ctb}'
        f'{"" if step == None else f"&step={str(step)}"}'
        f'{"" if not epsg else f"&epsg={str(epsg)}"}'
    ), None

    try:
        r = rq.get(url, headers=h)
    except:
        out = {"status" : -1, "json" : None, "http" : None}
    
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
            out = {
                "status" : 0,
                "json"   : None,
                "http"   : r.status_code
            }
    
    return out


def get_onefloc(headers: dict, fid: int | str, ictb: bool | None, geom: bool | None = None, ext: bool | None = None, epsg: int | None = None) -> dict:
    """
    Get one fire location.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    fid : int or str
        Fire location id.
    ictb : bool or None
        Include the related contributions.
    geom : bool, optional
        Include the geometry.
    ext : bool, optional
        Include the extent.
    epsg : int, optional
        Output EPSG code.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    rp = rest_params()
    p, d, _p = rp["PROTOCOL"], rp["DOMAIN"], rp["PORT"]

    show_ctb = "true" if ictb == True else "false" \
        if ictb == False else "false"

    url, out = (
        f'{p}://{d}:{_p}/floc/fireloc-i/{str(fid)}/?'
        f'geom={"false" if not geom else "true"}&'
        f'extent={"false" if not ext else "true"}&'
        f'contribs={show_ctb}'
        f'{"" if not epsg else f"&epsg={str(epsg)}"}'
    ), None

    try:
        r = rq.get(url, headers=headers)
    except:
        out = {"status" : -1, "json" : None, "http" : None}
    
    if not out:
        try:
            _r = r.json()

            out = {
                "status" : 1,
                "json"   : _r,
                "http"   : r.status_code
            }
        
        except:
            out = {
                "status" : 0,
                "json"   : None,
                "http"   : r.status_code
            }
    
    return out


def add_floc(headers: dict, data: dict) -> dict:
    """
    Add fire location results.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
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

    url = f'{p}://{d}:{_p}/floc/fireloc/'

    out = None
    
    try: 
        r = rq.post(url, headers=headers, data=js.dumps(data))
        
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


def up_floc(headers: dict, flocid: int | str, data: dict) -> dict:
    """
    Update a fire location.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    flocid : int or str
        Fire location id.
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

    url = f'{p}://{d}:{_p}/floc/fireloc-i/{flocid}/'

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


def floc_ctb(token: dict, flocid: int | str, ctbs: list) -> dict:
    """
    Relate a fire location with contributions.

    Parameters
    ----------
    token : dict
        Headers with the ``Authorization`` token.
    flocid : int or str
        Fire location id.
    ctbs : list
        Contribution ids.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url = f'{p}://{d}:{_p}/floc/floc-ctbs/{str(flocid)}/'

    out = None

    try: 
        r = rq.put(
            url, headers=token,
            data=js.dumps({"ctbs" : ctbs})
        )
        
    except Exception as e:
        print(e)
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


def add_flocrst(token: dict, floclyr: int | str, rst: str) -> dict:
    """
    Upload the raster of a fire location.

    Parameters
    ----------
    token : dict
        Headers with the ``Authorization`` token.
    floclyr : int or str
        Fire location id.
    rst : str
        Raster file.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url = f"{p}://{d}:{_p}/floc/floc-raster/{floclyr}/"

    out = None

    try:
        with open(rst, 'rb') as f:
            r = rq.post(
                url, files={'flocraster' : f},
                headers={'Authorization' : token['Authorization']}
            )
    except:
        out = {"status" : -1, "json" : None, "http" : None}
    
    if not out:
        try:
            _r = r.json()

            out = {
                "status" : 1,
                "json"   : _r,
                "http"   : r.status_code
            }
        
        except:
            out = {
                "status" : 0,
                "json"   : None,
                "http"   : r.status_code
            }
    
    return out


def get_floc_places(h: dict) -> dict:
    """
    List fire locations that still have no place name.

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

    url = f'{p}://{d}:{_p}/floc/floc-places/'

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


def get_floc_near_floc(h: dict, cstep: int | str, fstep: int | str) -> dict:
    """
    Older fire locations near the new ones.

    Parameters
    ----------
    h : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    cstep : int or str
        Contribution step.
    fstep : int or str
        Fire location step.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    rp = rest_params()
    p, d, _p = rp["PROTOCOL"], rp["DOMAIN"], rp["PORT"]

    qp  = f"?cstep={cstep}&fstep={fstep}"
    url = f'{p}://{d}:{_p}/floc/floc-near-floc/{qp}'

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

