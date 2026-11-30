"""
Open Route Service constants
"""

from __future__ import annotations

MAIN_URL = "https://api.openrouteservice.org/v2/"

ISOCHRONES_URL = 'https://api.openrouteservice.org/v2/isochrones/'


def ors_token() -> list[str] | str:
    """
    Return the OpenRouteService API key(s) (``ORS`` entry of ``open-route-
    service.json``).

    Returns
    -------
    list of str or str
        API key(s), as stored in the file.
    """

    import json, os

    d = json.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'open-route-service.json'
    ), 'r'))

    return d["ORS"]

