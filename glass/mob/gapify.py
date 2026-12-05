"""
Geoapify routing services.
"""

from __future__ import annotations


import requests as rq

from glass.cons.gapify import MAIN_URL
from glass.cons.gapify import get_gafy_token

def matrix_od(sources: list[dict], dest: list[dict], mode: str = 'walk') -> rq.Response:
    """
    Origin-destination matrix with the Geoapify Route Matrix API.

    Parameters
    ----------
    sources : list of dict
        Origins, e.g. ``[{'location': [lon, lat]}]``.
    dest : list of dict
        Destinations.
    mode : str, default 'walk'
        Travel mode (``'drive'``, ``'walk'``...).

    Returns
    -------
    requests.Response
        API response.
    """

    key = get_gafy_token()

    headers = {
        'Content-Type'  : 'application/json'
    }

    body = {
        'mode'    : mode,
        'sources' : sources,
        'targets' : dest
    }

    url = f'{MAIN_URL}routematrix?apiKey={key}'

    rsp = rq.post(url, json=body, headers=headers)

    return rsp

