"""
Darknet related
"""

from __future__ import annotations


def darkpath() -> str:
    """
    Path to the Darknet installation (from the photo classification settings
    file).

    Returns
    -------
    str
        Darknet folder.
    """

    import json as js
    import os

    cp = js.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'photo-class.json'
    ), 'r'))

    return cp["DARKNET"]


def photocls_param() -> dict:
    """
    Photo classification parameters read from a JSON file.

    Returns
    -------
    dict
        Parameters.
    """

    import json as js
    import os

    cp = js.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'photo-class.json'
    ), 'r'))

    return cp

