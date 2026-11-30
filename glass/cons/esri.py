"""
Constants for using ESRI services
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any


import requests as rq

"""GLOBAL VARIABLES"""

R_URL = (
    "https://route-api.arcgis.com/arcgis/rest/services/"
    "World/Route/NAServer/Route_World/solve?"
)

SA_URL = (
    'https://route-api.arcgis.com/arcgis/rest/services'
    '/World/ServiceAreas/NAServer/ServiceArea_World/'
    'solveServiceArea?'
)

CF_URL = (
    'https://route-api.arcgis.com/arcgis/rest/services/World/'
    'ClosestFacility/NAServer/ClosestFacility_World/'
    'solveClosestFacility?'
)

"""TV_URL = (
    "https://route.arcgis.com/arcgis/rest/services/World/ServiceAreas"
    "/NAServer/ServiceArea_World/retrieveTravelModes?"
)"""

TV_URL = (
    "https://route.arcgis.com/arcgis/rest/services/World/Route/NAServer/"
    "Route_World/retrieveTravelModes?"
)




"""
Tokens
"""

def rest_token() -> str:
    """
    Return the token for the ArcGIS location services (``ESRI`` entry of ``api-
    keys.json``). Tokens are created at
    https://developers.arcgis.com/dashboard/.

    Returns
    -------
    str
        API token.
    """

    import json, os

    data = json.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'api-keys.json'
    ), 'r'))

    return data["ESRI"]

"""
Travel modes
"""

def tvmodes() -> dict[str, Any]:
    """
    Download the travel modes supported by the ArcGIS routing service.

    Returns
    -------
    dict
        Raw JSON answer of ``retrieveTravelModes``.
    """

    token = rest_token()

    tvs = rq.get(TV_URL, params={'f' : 'json', 'token' : token})

    return tvs.json()


def get_tvmodes() -> list[dict[str, Any]]:
    """
    Return the travel modes supported by the ArcGIS routing service.

    Returns
    -------
    list of dict
        Content of ``supportedTravelModes``.

    Raises
    ------
    ValueError
        If the service does not answer with status 200.
    """

    token = rest_token()

    tvs = rq.get(TV_URL, params={'f' : 'json', 'token' : token})

    if tvs.status_code == 200:
        d = tvs.json()
        return d['supportedTravelModes']
    else:
        raise ValueError('Something went wrong with the request!')


def get_tv_by_impedancetype(impedance: str) -> dict[str, Any] | None:
    """
    Return the first ArcGIS travel mode that uses a given impedance attribute.

    Parameters
    ----------
    impedance : str
        Impedance attribute, e.g. ``'WalkTime'`` or ``'TravelTime'``.

    Returns
    -------
    dict or None
        Travel mode definition, or None if none uses the impedance.

    Raises
    ------
    ValueError
        If the service does not answer with status 200.
    """

    token = rest_token()

    tvs = rq.get(TV_URL, params={'f' : 'json', 'token' : token})

    if tvs.status_code == 200:
        tvdata = tvs.json()

        tmode = None

        for tv in tvdata.get('supportedTravelModes'):
            for r in tv['attributeParameterValues']:
                if r['attributeName'] == impedance:
                    tmode = tv
                    break
            
            if tmode:
                break
        
        return tmode
    
    else:
        raise ValueError('Something went wrong with the request!')

