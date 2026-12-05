"""
Make Requests to GeoServer
"""

from __future__ import annotations


import requests as rq
import json as js

from glass.fire.cons.rest import rest_params


def lstws(headers: dict) -> dict:
    """
    List GeoServer workspaces (through the FIRE API).

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url = f'{p}://{d}:{_p}/geosrv/workspaces/'

    out = None

    try:
        r = rq.get(url, headers=headers)
    except:
        out = {"status" : -1, "json" : None, "http" : None}
    
    if not out:
        try:
            _r = r.json()

            if r.status_code == 200:
                data = _r["data"]
            
            else:
                data = _r
            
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


def lststore(headers: dict, wsname: str) -> dict:
    """
    List the stores of a workspace.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    wsname : str
        Workspace.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url = f'{p}://{d}:{_p}/geosrv/{wsname}/stores/'

    out = None

    try:
        r = rq.get(url, headers=headers)
    except:
        out = {"status" : -1, "json" : None, "http" : None}
    
    if not out:
        try:
            _r = r.json()

            if r.status_code == 200:
                data = _r["data"]
            
            else:
                data = _r
            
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


def addws(headers: dict, wsname: str) -> dict:
    """
    Create a workspace.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    wsname : str
        Workspace.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url = f'{p}://{d}:{_p}/geosrv/workspaces/'

    out = None

    try:
        r = rq.post(url, headers=headers, data=js.dumps({
            'workspace' : wsname
        }))
    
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


def addstore(headers: dict, wsname: str, source: str, store: str, _type: str) -> dict:
    """
    Create a store.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    wsname : str
        Workspace.
    source : str
        Data source (database or file).
    store : str
        Store name.
    _type : str
        ``'psql'`` or ``'raster'``.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url = f'{p}://{d}:{_p}/geosrv/{wsname}/stores/'

    out = None

    try:
        r = rq.post(url, headers=headers, data=js.dumps({
            'store' : store, 'source' : source,
            "store_type" : _type
        }))
    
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


def lstlyr(headers: dict) -> dict:
    """
    List layers.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url = f'{p}://{d}:{_p}/geosrv/layers/'

    out = None

    try:
        r = rq.get(url, headers=headers)
    
    except:
        out = {"status" : -1, "json" : None, "http" : None}

    if not out:
        try:
            _r = r.json()

            if r.status_code == 200:
                data = _r["data"]
            
            else:
                data = _r
            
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


def addlyr(headers: dict, source: str, wsname: str, store: str, _type: str) -> dict:
    """
    Publish a layer.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    source : str
        Table or raster.
    wsname : str
        Workspace.
    store : str
        Store.
    _type : str
        ``'psql'`` or ``'raster'``.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url, out = f'{p}://{d}:{_p}/geosrv/layers/', None

    try:
        r = rq.post(url, headers=headers, data=js.dumps({
            'source' : source, 'workspace' : wsname,
            'store' : store, "store_type" : _type
        }))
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


def up_lyr_style(headers: dict, lyr: str, style: str) -> dict:
    """
    Set the default style of a layer.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    lyr : str
        Layer.
    style : str
        Style.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url, out = f'{p}://{d}:{_p}/geosrv/layer/{lyr}/', None

    try:
        r = rq.put(
            url, headers=headers,
            data=js.dumps({'style' : style})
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


def rmlyr(headers: dict, layer: str) -> rq.Response:
    """
    Delete a layer.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    layer : str
        Layer.

    Returns
    -------
    requests.Response
        Response.
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url = f'{p}://{d}:{_p}/geosrv/layer/{layer}/'

    r = rq.delete(url, headers=headers)

    return r


def add_style(headers: dict, name: str) -> dict:
    """
    Create a style.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    name : str
        Style name.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url, out = f'{p}://{d}:{_p}/geosrv/styles/', None

    try:
        r = rq.post(
            url, headers=headers,
            data=js.dumps({'name' : name})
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


def add_sld(headers: dict, style: str, d_: dict) -> dict:
    """
    Upload the SLD of a style.

    Parameters
    ----------
    headers : dict
        Request headers with the authentication token (see
        :func:`glass.fire.api.get_headers`).
    style : str
        Style name.
    d_ : dict
        Request body with the SLD.

    Returns
    -------
    dict
        ``status`` (1 success, 0 response not JSON, -1 request failed), ``json``
        (response body, or its ``data`` field for listings) and ``http`` (status
        code).
    """

    params = rest_params()
    p, d, _p = params["PROTOCOL"], params["DOMAIN"], params["PORT"]

    url, out = f'{p}://{d}:{_p}/geosrv/style/{style}/', None

    try:
        r = rq.put(url, headers=headers, data=js.dumps(d_))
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

