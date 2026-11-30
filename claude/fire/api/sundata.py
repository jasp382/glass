"""
Interect with Sun declination/ascension endpoints
"""

from __future__ import annotations

import requests as rq
import json as js

from glass.fire.cons.rest import rest_params


def get_sun_decl_as(headers: dict, datehour: str | None = None, endtime: str | None = None) -> dict:
    """
    Get sun declination/right ascension records.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    datehour : str, optional
        Start date/hour.
    endtime : str, optional
        End time.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    prm = rest_params()

    p, d, _p = prm["PROTOCOL"], prm["DOMAIN"], prm["PORT"]

    qp = '' if not datehour and not endtime else f"?datetime={str(datehour)}" \
        if datehour and not endtime else \
            f"?startime={str(datehour)}&endtime={str(endtime)}" \
                if datehour and endtime else ''

    url = f'{p}://{d}:{_p}/floc/sun-declination/{qp}'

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
                "json"   : data,
                "http"   : r.status_code
            }
        
        except:
            out = {
                "status" : 0,
                "http" : r.status_code
            }
        
    return out


def add_sun_decl_asc(headers: dict, data: dict) -> dict:
    """
    Add sun declination/right ascension records.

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

    url = f'{p}://{d}:{_p}/floc/sun-declination/'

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
                "json"   : None,
                "http"   : r.status_code
            }
    
    return out

