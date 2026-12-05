"""
Photo Classification related
"""

from __future__ import annotations


import requests as rq
import json as js

from glass.fire.cons.rest import rest_params


def get_photoattrs(h: dict) -> dict:
    """
    List photo classification attributes.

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

    url = f"{p}://{d}:{_p}/floc/photocls-attrs/"

    r = rq.get(url, headers=h)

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
            out = {
                "status" : 0,
                "http"   : r.status_code
            }
    
    return out



def add_photoattr(h: dict, attr: dict) -> dict:
    """
    Add a photo classification attribute.

    Parameters
    ----------
    h : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    attr : dict
        Attribute.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    rp = rest_params()
    p, d, _p = rp["PROTOCOL"], rp["DOMAIN"], rp["PORT"]

    url = f"{p}://{d}:{_p}/floc/photocls-attrs/"

    out = None

    try:
        r = rq.post(url, headers=h, data=js.dumps(attr))
    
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



# -------------------------------------- #
# -------------- Procedures ------------ #

def get_photoprcd(h: dict, stepone: int | None = None, steptwo: int | None = None, stepthree: int | None = None,
                  stepfour: int | None = None) -> dict:
    """
    List photo processing procedures filtered by step status.

    Parameters
    ----------
    h : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    stepone : int, optional
        Status of step 1.
    steptwo : int, optional
        Status of step 2.
    stepthree : int, optional
        Status of step 3.
    stepfour : int, optional
        Status of step 4.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    qp = "" if stepone == None and steptwo == None and stepthree == None \
        and stepfour == None else "?{}{}{}{}".format(
            "" if stepone==None else f"stepone={str(stepone)}&",
            "" if steptwo==None else f"steptwo={str(steptwo)}&",
            "" if stepthree==None else f"stepthree={str(stepthree)}&",
            "" if stepfour==None else f"stepfour={str(stepfour)}"
        )

    url = f'{p}://{d}:{_p}/floc/photo-prcds/{qp}'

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
            out = {
                "status" : 0,
                "http"   : r.status_code
            }

    return out


def add_prcd(h: dict, dd: dict) -> dict:
    """
    Add a photo procedure.

    Parameters
    ----------
    h : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    dd : dict
        Request body.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    source = 'cmems' if source != 'sentinel' else source

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url = f'{p}://{d}:{_p}/prcd/{source}/'

    out = None

    try:
        r = rq.post(url, headers=h, data=js.dumps(dd))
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


def update_prcd(h: dict, source: str, prid: int | str, dd: dict) -> dict:
    """
    Update a procedure.

    Parameters
    ----------
    h : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    source : str
        ``'sentinel'`` or ``'cmems'``.
    prid : int or str
        Procedure id.
    dd : dict
        New values.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    source = 'cmems' if source != 'sentinel' else source

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url = f'{p}://{d}:{_p}/prcd/{source}/{str(prid)}/'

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
                "json" : _r,
                "http" : r.status_code
            }
        
        except:
            out = {
                "status" : 0,
                "http" : r.status_code
            }

    return out

# -------------------------------------- #
# -------------------------------------- #

# -------------------------------------- #
# ------ Classification results -------- #

def add_photocls(token: dict, data: dict) -> dict:
    """
    Add photo classification results.

    Parameters
    ----------
    token : dict
        Headers with the ``Authorization`` token.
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

    url = f'{p}://{d}:{_p}/floc/photos-class/'

    out = None

    try: 
        r = rq.post(url, headers=token, data=js.dumps(data))
        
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

