"""
GeoServer properties: capabilities documents and layer extents.
"""

from __future__ import annotations

from typing import Any


def get_capabilities(service: str = 'wms', version: str = '1.3.0',
                     ws: str | None = None) -> dict[str, Any]:
    """
    Download and parse the capabilities document of an OGC service.

    Parameters
    ----------
    service : str, default 'wms'
        ``'wms'``, ``'wfs'``, ``'wcs'`` or ``'wmts'``.
    version : str, default '1.3.0'
        Service version.
    ws : str, optional
        Workspace (virtual service limited to that workspace).

    The request is authenticated with the configured user, so layers
    restricted to that user are listed too.

    Returns
    -------
    dict
        Document converted with ``xmltodict``.

    Raises
    ------
    requests.HTTPError
        If GeoServer does not answer with status 200.
    """

    import requests
    import xmltodict

    from glass.wg.gsrv import _verify, base_url, gsrv_conf

    c = gsrv_conf()
    root = base_url(c) + (f'/{ws}' if ws else '')

    r = requests.get(f'{root}/ows', params={
        'service': service.upper(), 'version': version,
        'request': 'GetCapabilities'
    }, auth=(c['USER'], c['PASSWORD']),
       timeout=float(c.get('TIMEOUT', 60)), verify=_verify(c))

    r.raise_for_status()

    return xmltodict.parse(r.content)


def lyrext(work: str, lyr: str) -> dict[str, float]:
    """
    Return the geographic extent (EPSG:4326) of a layer.

    Reads the ``latLonBoundingBox`` of the layer resource (feature type or
    coverage) through the REST API.

    Parameters
    ----------
    work : str
        Workspace.
    lyr : str
        Layer name.

    Returns
    -------
    dict
        ``{"min_x", "max_x", "min_y", "max_y"}``, or an empty dict if the
        layer or its extent could not be read.
    """

    from glass.wg.gsrv import rest

    hdr = {'Accept': 'application/json'}

    # the resource href is absolute and may use GeoServer's proxy base URL,
    # so only the part after /rest/ is kept
    layer = rest(
        'GET', f'workspaces/{work}/layers/{lyr}', ok=(200,), headers=hdr,
        parse=lambda r: r.json()['layer']['resource']['href'].split('/rest/', 1)[1]
    )

    if layer["status"] != 1:
        return {}

    def _bbox(r):
        js = r.json()
        res = js.get('featureType') or js.get('coverage')
        return res['latLonBoundingBox']

    bb = rest('GET', layer["data"], ok=(200,), headers=hdr, parse=_bbox)

    if bb["status"] != 1:
        return {}

    b = bb["data"]

    return {
        'min_x': float(b['minx']), 'max_x': float(b['maxx']),
        'min_y': float(b['miny']), 'max_y': float(b['maxy'])
    }
