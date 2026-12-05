"""
Manage Contributions
"""

from __future__ import annotations

import requests as rq
import json as js

from glass.fire.cons.rest import rest_params
from glass.pys.web   import get_file


def get_ctb(headers: dict, userid: int | str | None = None, epsg: int | str | None = None, geom: bool | None = None,
            ugeom: bool | None = None, geombf: bool | None = None, geomc_isna: bool | None = None,
            place_isna: bool | None = None, stime: str | None = None, etime: str | None = None,
            photostatus: int | None = None, strips: int | None = None) -> dict:
    """
    List volunteer contributions.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    userid : int or str, optional
        Only contributions of this user.
    epsg : int or str, optional
        Output EPSG code (3763).
    geom : bool, optional
        Include the geometry.
    ugeom : bool, optional
        Include the user location.
    geombf : bool, optional
        Include the buffer geometry.
    geomc_isna : bool, optional
        Filter by missing (True) or existing (False) computed geometry.
    place_isna : bool, optional
        Filter by missing/existing place.
    stime : str, optional
        Start time.
    etime : str, optional
        End time.
    photostatus : int, optional
        Photo classification status.
    strips : int, optional
        Strips filter.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    epsg = '3763' if not epsg else str(epsg)

    rp = rest_params()
    p, d, _p = rp["PROTOCOL"], rp["DOMAIN"], rp["PORT"]

    geomcisna = "true" if geomc_isna == True else "false" \
        if geomc_isna == False else ""
    
    placeisna = "true" if place_isna == True else "false" \
        if place_isna == False else ""

    url = (
        f'{p}://{d}:{_p}/volu/contributions/?epsg={epsg}'
        '&geomc=true&geombfc=true'
        f'{"" if not geom else "&geom=true"}'
        f'{"" if not ugeom else "&usergeom=true"}'
        f'{"" if not geombf else "&geombf=true"}'
        f'{"" if not userid else "&userid=" + str(userid)}'
        f'{"" if not geomcisna != "" else "&geomcisna=" + geomcisna}'
        f'{"" if not placeisna != "" else "&placeisna=" + placeisna}'
        f'{"" if not stime else f"&starttime={stime}"}'
        f'{"" if not etime else f"&endtime={etime}"}'
        f'{"" if strips == None else f"&strips={str(strips)}"}'
        f'{"" if photostatus == None else f"&photostatus={str(photostatus)}"}'
    )

    out = None

    try:
        r = rq.get(url, headers=headers)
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


def add_contrib(headers: dict, data: dict) -> dict:
    """
    Add a contribution.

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

    url = f'{p}://{d}:{_p}/volu/contributions/'

    out = None
    
    try: 
        r = rq.post(url, headers=headers, data=js.dumps(data))
        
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


def update_ctb(h: dict, ctbid: int | str, dd: dict) -> dict:
    """
    Update a contribution.

    Parameters
    ----------
    h : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    ctbid : int or str
        Contribution id.
    dd : dict
        New values.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    pp = rest_params()
    p, d, _p = pp["PROTOCOL"], pp["DOMAIN"], pp["PORT"]

    url = f'{p}://{d}:{_p}/volu/contribution/{str(ctbid)}/'

    out = None

    try:
        r = rq.put(url, headers=h, data=js.dumps(dd))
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


def get_onectb(headers: dict, fid: int | str, geom: bool | None = None, geombf: bool | None = None, epsg: int | None = None) -> dict:
    """
    Get one contribution.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    fid : int or str
        Contribution id.
    geom : bool, optional
        Include the geometry.
    geombf : bool, optional
        Include the buffer geometry.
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

    url, out = (
        f'{p}://{d}:{_p}/volu/contribution/{str(fid)}/?'
        f'geom={"false" if not geom else "true"}&'
        f'geombf={"false" if not geombf else "true"}'
        f'{"" if not epsg else f"epsg={str(epsg)}"}'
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


def download_ctbphoto(token: dict, picname: str, out: str) -> dict:
    """
    Download the photo of a contribution.

    Parameters
    ----------
    token : dict
        Headers with the ``Authorization`` token.
    picname : str
        Photo name.
    out : str
        Output file.

    Returns
    -------
    dict
        ``photo`` (file or None), ``http`` and ``status``.
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url = f'{p}://{d}:{_p}/volu/photo-download/{picname}/'

    try:
        photo, http = get_file(url, out, token=token)

        out = {"photo" : photo, "http" : http, "status" : 1}

    except:
        out = {"photo" : None, "http" : None, "status" : -1}

    return out



def up_ctbazimute(h: dict, ctbid: int | str, geom: str, pid: int | str, dd: dict) -> dict:
    """
    Update the azimuth of a contribution.

    Parameters
    ----------
    h : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    ctbid : int or str
        Contribution id.
    geom : str
        Geometry identifier.
    pid : int or str
        Photo id.
    dd : dict
        New values.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    pp = rest_params()
    p, d, _p = pp["PROTOCOL"], pp["DOMAIN"], pp["PORT"]

    url = (
        f'{p}://{d}:{_p}/volu/ctb-azimute/'
        f'{str(ctbid)}/{str(geom)}/{str(pid)}/'
    )

    out = None

    try:
        r = rq.put(url, headers=h, data=js.dumps(dd))
    except:
        out = {"status" : -1}
    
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
                "http"   : r.status_code
            }
    
    return out


def get_ctb_with_places(h: dict) -> dict:
    """
    List the contributions that still have no place name.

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

    url = f'{p}://{d}:{_p}/volu/ctb-places/'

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


def get_ctbrst(token: dict, ctbfid: int | str, outrst: str) -> dict:
    """
    Download the raster of a contribution.

    Parameters
    ----------
    token : dict
        Headers with the ``Authorization`` token.
    ctbfid : int or str
        Contribution id.
    outrst : str
        Output raster.

    Returns
    -------
    dict
        ``raster``, ``status`` and ``http``.
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url = f'{p}://{d}:{_p}/volu/fx-download/{str(ctbfid)}/'

    try:
        rst, http = get_file(url, outrst, token=token)
        out = {
            "raster" : rst,
            "status" : 1,
            "http"   : http
        }
    
    except:
        out = {"status" : -1, "http" : 500}
    
    return out


def add_ctbrst(token: dict, ctb: int | str, rst: str) -> dict:
    """
    Upload the raster of a contribution.

    Parameters
    ----------
    token : dict
        Headers with the ``Authorization`` token.
    ctb : int or str
        Contribution id.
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

    url = f"{p}://{d}:{_p}/volu/ctb-fx/{ctb}/"

    out = None

    try:
        with open(rst, 'rb') as f:
            r = rq.post(
                url, files={'fxrst' : f},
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



def ctb_intersections(headers: dict, step: int | str) -> dict:
    """
    Intersections between contributions of a processing step.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    step : int or str
        Step.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    rp = rest_params()
    p, d, _p = rp["PROTOCOL"], rp["DOMAIN"], rp["PORT"]

    url = f'{p}://{d}:{_p}/volu/ctb-i-ctb/{str(step)}/'

    out = None

    try:
        r = rq.get(url, headers=headers)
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


def ctb_groups_valid(headers: dict, ctbs: list[int | str]) -> dict:
    """
    Validate a group of contributions and return new groups if needed.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    ctbs : list
        Contribution ids.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    rp = rest_params()
    p, d, _p = rp["PROTOCOL"], rp["DOMAIN"], rp["PORT"]

    _ctbs = [str(c) for c in ctbs]

    qp = f'?ctbs={",".join(_ctbs)}'

    url = f'{p}://{d}:{_p}/volu/ctb-val/{qp}'

    out = None

    try:
        r = rq.get(url, headers=headers)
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

