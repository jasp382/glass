"""
GeoServer REST API client.

Written for the REST API of GeoServer 3.0 (also valid for 2.2x, whose API
is the same for the endpoints used here). All requests send and receive
JSON; no temporary files are written.

Connection parameters are read from ``glass/cons/con-geoserver.json``:

``PROTOCOL``, ``HOST``, ``PORT``, ``USER``, ``PASSWORD``
    Required.
``PATH``
    Context path of the web application (default ``"geoserver"``; use
    ``""`` when GeoServer is served at the root).
``VERIFY``
    Verify TLS certificates (default ``true``).
``TIMEOUT``
    Request timeout in seconds (default ``60``).

Every function that calls the REST API returns a dict::

    {"status": 1 | 0 | -1, "http": <status code> | None, "data": ...}

``status`` is 1 on success, 0 when GeoServer answered with an unexpected
status code (``data`` holds its message) and -1 when the request could not
be sent (``data`` holds the error).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable

if TYPE_CHECKING:
    import requests


def gsrv_conf() -> dict[str, Any]:
    """
    Read the GeoServer connection parameters.

    Returns
    -------
    dict
        Content of ``glass/cons/con-geoserver.json``.
    """

    from glass.cons.gsrv import con_gsrv

    return con_gsrv()


def base_url(conf: dict[str, Any] | None = None) -> str:
    """
    Return the base URL of the GeoServer web application.

    Parameters
    ----------
    conf : dict, optional
        Connection parameters; read with :func:`gsrv_conf` if omitted.

    Returns
    -------
    str
        E.g. ``'http://localhost:8080/geoserver'``.
    """

    c = conf or gsrv_conf()

    path = str(c.get('PATH', 'geoserver')).strip('/')
    url = f"{c['PROTOCOL']}://{c['HOST']}:{c['PORT']}"

    return f'{url}/{path}' if path else url


def _verify(conf: dict[str, Any]) -> bool:
    """
    Read the ``VERIFY`` option of a connection, accepting booleans or strings.

    Parameters
    ----------
    conf : dict
        Connection settings.

    Returns
    -------
    bool
        Whether to verify TLS certificates (True if absent).
    """

    v = conf.get('VERIFY', True)

    if isinstance(v, str):
        return v.strip().lower() not in ('false', '0', 'no')

    return bool(v)


def rest(method: str, path: str, ok: tuple[int, ...] = (200, 201),
         parse: Callable[[requests.Response], Any] | None = None,
         **kwargs: Any) -> dict[str, Any]:
    """
    Send a request to the GeoServer REST API.

    Parameters
    ----------
    method : str
        HTTP method (``'GET'``, ``'POST'``, ``'PUT'``, ``'DELETE'``).
    path : str
        Path after ``/rest/``, e.g. ``'workspaces'`` or
        ``'workspaces/ws/datastores'``. A full URL is used as given.
    ok : tuple of int, default (200, 201)
        Status codes that mean success.
    parse : callable, optional
        Function that receives the response and returns the ``data`` of the
        result. Without it, ``data`` is None on success.
    **kwargs
        Passed to ``requests.request`` (``json``, ``data``, ``params``,
        ``headers``, ...).

    Returns
    -------
    dict
        ``{"status", "http", "data"}`` as described in the module docstring.
    """

    import requests

    c = gsrv_conf()

    url = path if path.startswith(('http://', 'https://')) else \
        f"{base_url(c)}/rest/{path.lstrip('/')}"

    kwargs.setdefault('timeout', float(c.get('TIMEOUT', 60)))
    kwargs.setdefault('verify', _verify(c))

    try:
        r = requests.request(
            method, url, auth=(c['USER'], c['PASSWORD']), **kwargs
        )

    except requests.RequestException as e:
        return {"status": -1, "http": None, "data": str(e)}

    if r.status_code not in ok:
        return {"status": 0, "http": r.status_code, "data": r.text}

    if not parse:
        return {"status": 1, "http": r.status_code, "data": None}

    try:
        data = parse(r)

    except (ValueError, KeyError, TypeError) as e:
        return {
            "status": 0, "http": r.status_code,
            "data": f"Unexpected response from GeoServer: {e}"
        }

    return {"status": 1, "http": r.status_code, "data": data}


def items(js: Any, outer: str, inner: str) -> list[dict[str, Any]]:
    """
    Extract a list of items from a GeoServer JSON listing.

    GeoServer returns ``{"workspaces": ""}`` when a list is empty and may
    return a single object instead of a list; both cases are handled.

    Parameters
    ----------
    js : Any
        Decoded JSON, e.g. ``{"workspaces": {"workspace": [...]}}``.
    outer : str
        Outer key (``'workspaces'``).
    inner : str
        Inner key (``'workspace'``).

    Returns
    -------
    list of dict
        Items (each usually with ``name`` and ``href``).
    """

    v = js.get(outer) if isinstance(js, dict) else None

    if not isinstance(v, dict):
        return []

    lst = v.get(inner, [])

    return lst if isinstance(lst, list) else [lst]


def backup(backup_file: str) -> dict[str, Any]:
    """
    Start a backup of the GeoServer configuration.

    Requires the *Backup and Restore* extension.

    Parameters
    ----------
    backup_file : str
        Path of the backup archive on the GeoServer machine (overwritten if
        it exists).

    Returns
    -------
    dict
        Result; ``data`` is the decoded execution summary.
    """

    return rest('POST', 'br/backup/', json={
        "backup": {"archiveFile": backup_file, "overwrite": True}
    }, ok=(200, 201), parse=lambda r: r.json())
