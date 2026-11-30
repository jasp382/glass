"""
GeoServer Views
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.http import HttpRequest, HttpResponse


# REST Framework Dependencies
from rest_framework.views import APIView
from rest_framework.response import Response
from django.http import Http404
from rest_framework import status
from rest_framework import permissions
from rest_framework.parsers import JSONParser


def get_wms(request: HttpRequest, work: str) -> HttpResponse:
    """
    Proxy a GeoServer WMS request of a workspace.

    Parameters
    ----------
    request : django.http.HttpRequest
        Request (WMS GET parameters).
    work : str
        GeoServer workspace.

    Returns
    -------
    django.http.HttpResponse
        Map image.
    """

    import requests
    from django.http    import HttpResponse
    from glass.wg.gsrv  import base_url

    r = requests.get(f'{base_url()}/{work}/wms', params={
        'service'     : request.GET['service'],
        'version'     : request.GET['version'],
        'request'     : request.GET['request'],
        'layers'      : request.GET['layers'],
        'width'       : request.GET['width'],
        'height'      : request.GET['height'],
        'bbox'        : request.GET['bbox'],
        'format'      : request.GET['format'],
        'transparent' : request.GET['transparent'],
        'styles'      : request.GET['styles'],
        'srs'         : request.GET['srs']
    }, timeout=60)

    return HttpResponse(
        r.content, content_type=r.headers.get('Content-Type', 'image/png')
    )


class GetWfs(APIView):
    """
    Return WFS in JSON
    """

    parser_classes = [JSONParser]

    def get(self, request: HttpRequest, work: str, lyr: str, format: str | None = None) -> Response:
        """
        Proxy a GeoServer WFS GetFeature request (GeoJSON).

        Parameters
        ----------
        request : django.http.HttpRequest
            Request.
        work : str
            Workspace.
        lyr : str
            Layer.
        format : str, optional
            DRF format suffix.

        Returns
        -------
        rest_framework.response.Response
            Features.
        """

        import requests
        from glass.wg.gsrv import base_url

        # Request data
        data = request.data

        params = {
            'service': 'WFS', 'version': '2.0.0', 'request': 'GetFeature',
            'typeNames': f'{work}:{lyr}', 'outputFormat': 'application/json'
        }

        if 'val' in data and 'attr' in data:
            val = str(data['val']).replace("'", "''")
            params['cql_filter'] = f"{data['attr']}='{val}'"
    
        if 'count' in data:
            params['count'] = str(data['count'])

        r = requests.get(
            f'{base_url()}/{work}/ows', params=params,
            headers={'Accept' : 'application/json'}, timeout=60
        )
        wfs = r.json()

        return Response(wfs, status=status.HTTP_200_OK)


class FeatureInfo(APIView):
    """
    Return GetFeatureInfo
    """
    def get(self, request: HttpRequest, work: str, lyr: str, format: str | None = None) -> Response:
        """
        Proxy a GeoServer WMS GetFeatureInfo request (JSON).

        Parameters
        ----------
        request : django.http.HttpRequest
            Request.
        work : str
            Workspace.
        lyr : str
            Layer.
        format : str, optional
            DRF format suffix.

        Returns
        -------
        rest_framework.response.Response
            Feature info.
        """

        import requests
        from glass.wg.gsrv import base_url

        data = request.data
        qlyr = f'{work}:{lyr}'

        r = requests.get(f'{base_url()}/wms', params={
            'SERVICE': 'WMS', 'VERSION': '1.1.1', 'REQUEST': 'GetFeatureInfo',
            'INFO_FORMAT': 'application/json',
            'EXCEPTIONS': 'application/vnd.ogc.se_xml',
            'LAYERS': qlyr, 'QUERY_LAYERS': qlyr,
            'WIDTH': data['WIDTH'], 'HEIGHT': data['HEIGHT'],
            'X': data['X'], 'Y': data['Y'], 'BBOX': data['BBOX'],
            'SRS': 'EPSG:4326'
        }, headers={'Accept': 'application/json'}, timeout=60)

        return Response(r.json(), status=status.HTTP_200_OK)


class LayerExtent(APIView):
    def get(self, request: HttpRequest, work: str, lyr: str, format: str | bool | None = True) -> Response:
        """
        Extent of a GeoServer layer as JSON.

        Parameters
        ----------
        request : django.http.HttpRequest
            Request.
        work : str
            Workspace.
        lyr : str
            Layer.
        format : str or bool, optional
            DRF format suffix.

        Returns
        -------
        rest_framework.response.Response
            Extent.
        """

        from glass.wg.gsrv.prop import lyrext

        # Get layer extent
        extent = lyrext(work, lyr)
    
        return Response(extent, status=status.HTTP_200_OK)

