"""
HTTP helpers: requests to JSON APIs and file downloads.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any


import requests
import json

"""
From Web to Python Objects
"""


def data_from_get(url: str, getParams: dict | None = None, auth: Any = None) -> Any:
    """
    Send a GET request and decode the JSON response.

    Parameters
    ----------
    url : str
        Endpoint.
    getParams : dict, optional
        Query string parameters.
    auth : tuple or requests.auth.AuthBase, optional
        Authentication passed to ``requests.get``.

    Returns
    -------
    Any
        Decoded JSON (usually a dict or list).
    """
    
    response = requests.get(
        url=url, params=getParams,
        headers={'content-type' : 'application/json'},
        auth=auth
    )
    
    return json.loads(response.text)


def http_to_json(url: str, ojson: str | None = None) -> Any:
    """
    Download JSON from an endpoint, optionally saving it to a file.

    Parameters
    ----------
    url : str
        Endpoint (GET).
    ojson : str, optional
        Output JSON file.

    Returns
    -------
    Any
        The decoded JSON if ``ojson`` is None; otherwise ``ojson``.
    """

    data = data_from_get(url)

    if not ojson:
        return data
    
    else:
        with open(ojson, 'w') as ff:
            json.dump(data, ff)

        return ojson


def data_from_post(url: str, postdata: dict, head: str = 'application/json',
    credentials: Any = None) -> Any:
    """
    Send a POST request with a JSON body and decode the JSON response.

    The HTTP status code is printed.

    Parameters
    ----------
    url : str
        Endpoint.
    postdata : dict
        Body, serialised as JSON.
    head : str, default 'application/json'
        Value of the ``content-type`` header.
    credentials : tuple or requests.auth.AuthBase, optional
        Authentication passed to ``requests.post``.

    Returns
    -------
    Any
        Decoded JSON response.
    """
    
    r = requests.post(
        url, data=json.dumps(postdata),
        headers={'content-type' : head},
        auth=credentials
    )

    print(r.status_code)
    
    return r.json()


"""
Get Files from the Internet
"""

def get_file(url: str, output: str, useWget: bool | None = None,
             quiet: bool | None = None, token: str | None = None) -> str | None:
    """
    Download a file.

    Parameters
    ----------
    url : str
        File address.
    output : str
        Path where the file is saved.
    useWget : bool, optional
        If True, download with ``wget`` (Linux) instead of ``requests``.
    quiet : bool, optional
        With ``useWget``, run ``wget --quiet``.
    token : str, optional
        With ``useWget``, bearer token sent in the ``Authorization`` header.

    Returns
    -------
    str or None
        ``output``, or ``None`` if ``wget`` failed.
    """
    
    if not useWget:
        r = requests.get(url, allow_redirects=True)
    
        with open(output, 'wb') as f:
            f.write(r.content)
    
    else:
        """ On Linux Use WGET """
        
        from glass.pys import execmd

        _quiet = "" if not quiet else " --quiet"
        header = "" if not token else f" --header \"Authorization: Bearer {token}\""
        
        outcmd = execmd((
            "wget"
            f"{_quiet}{header}"
            f" -O {output} '{url}'"
        ), raiseError=None)

        if outcmd == None:
            return None
    
    return output


def get_file_post(url: str, output: str, params: dict,
                  credentials: Any = None) -> tuple[int, str | requests.Response]:
    """
    Download a file returned by a POST request.

    Parameters
    ----------
    url : str
        Endpoint.
    output : str
        Path where the file is saved.
    params : dict
        Body of the request, serialised as JSON.
    credentials : tuple or requests.auth.AuthBase, optional
        Authentication passed to ``requests.post``.

    Returns
    -------
    tuple
        ``(1, output)`` on success. ``(0, response)`` if the server answered with
        JSON instead of a file (usually an error message).
    """

    r  = requests.post(
        url, data=json.dumps(params),
        headers={'content-type' : 'application/json'},
        auth=credentials
    )
    
    if r.headers.get('content-type') == 'application/json':
        # It means that something went wrong
        return 0, r
    
    with open(output, 'wb') as f:
        f.write(r.content)
    
    return 1, output


def get_file_via_scp(host: str, username: str, hostpath: str, outpath: str,
                     privateKey: str | None = None) -> str:
    """
    Copy a file from a remote host with ``scp``.

    Parameters
    ----------
    host : str
        Remote host name or IP.
    username : str
        User on the remote host.
    hostpath : str
        Path of the file on the remote host.
    outpath : str
        Local destination.
    privateKey : str, optional
        Path to the SSH private key (``scp -i``).

    Returns
    -------
    str
        ``outpath``.
    """
    
    from glass.pys import execmd
    
    outcmd = execmd((
        f"scp {f'-i {privateKey} ' if privateKey else ''}"
        f"{username}@{host}:{hostpath} {outpath}"
    ))

    return outpath

