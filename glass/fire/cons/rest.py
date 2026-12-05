"""
FIREAPI REST API connection parameters
"""

from __future__ import annotations


def rest_params() -> dict:
    """
    Connection parameters of the FIRE REST API (protocol, domain, port,
    credentials) read from a JSON file.

    Returns
    -------
    dict
        Parameters.
    """

    import json, os

    v = json.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'rest.json'
    ), 'r'))

    return v