"""
Geoapify constants
"""

from __future__ import annotations

MAIN_URL = 'https://api.geoapify.com/v1/'

def get_gafy_token() -> str:
    """
    Return the Geoapify API key (``GEOAPIFY`` entry of ``api-keys.json``).

    Returns
    -------
    str
        API key.
    """

    import json, os

    d = json.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'api-keys.json'
    ), 'r'))

    return d["GEOAPIFY"]

