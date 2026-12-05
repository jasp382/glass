"""
Conection to fireloc web application
"""

from __future__ import annotations


def con_webapp() -> dict:
    """
    Connection settings of the Fireloc web application read from a JSON file.

    Returns
    -------
    dict
        Settings.
    """
    import json as js
    import os

    cp = js.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'client-app.json'
    ), 'r'))

    return cp

