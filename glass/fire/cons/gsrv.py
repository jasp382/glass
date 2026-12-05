"""
Constants for GeoServer Operations
"""

from __future__ import annotations


def con_gsrv() -> dict:
    """
    GeoServer connection settings read from ``con-geoserver.json``.

    Returns
    -------
    dict
        Settings.
    """

    import json as js
    import os

    cp = js.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'con-geoserver.json'
    ), 'r'))

    return cp

