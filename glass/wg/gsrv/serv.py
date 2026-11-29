"""
Use GeoServer OGC services inside a Django application.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.http import HttpRequest, JsonResponse


def get_feature_info(request: HttpRequest, workspace: str, layer: str,
                     host: str, port: str | int, protocol: str,
                     path: str = 'geoserver') -> JsonResponse:
    """
    Forward a WMS GetFeatureInfo request to GeoServer and return the answer
    as JSON.

    Parameters
    ----------
    request : django.http.HttpRequest
        Request with the query parameters ``WIDTH``, ``HEIGHT``, ``X``,
        ``Y`` and ``BBOX`` (EPSG:4326).
    workspace : str
        Workspace.
    layer : str
        Layer name.
    host : str
        GeoServer host.
    port : str or int
        GeoServer port.
    protocol : str
        ``'http'`` or ``'https'``.
    path : str, default 'geoserver'
        Context path of GeoServer.

    Returns
    -------
    django.http.JsonResponse
        GeoServer answer (GeoJSON feature collection).
    """

    import requests
    from django.http import JsonResponse

    root = f'{protocol}://{host}:{port}' + (f'/{path.strip("/")}' if path else '')
    qlyr = f'{workspace}:{layer}'

    r = requests.get(f'{root}/wms', params={
        'SERVICE': 'WMS', 'VERSION': '1.1.1', 'REQUEST': 'GetFeatureInfo',
        'INFO_FORMAT': 'application/json',
        'EXCEPTIONS': 'application/vnd.ogc.se_xml',
        'LAYERS': qlyr, 'QUERY_LAYERS': qlyr,
        'WIDTH': request.GET['WIDTH'], 'HEIGHT': request.GET['HEIGHT'],
        'X': request.GET['X'], 'Y': request.GET['Y'],
        'BBOX': request.GET['BBOX'], 'SRS': 'EPSG:4326'
    }, headers={'Accept': 'application/json'}, timeout=60)

    return JsonResponse(r.json())
