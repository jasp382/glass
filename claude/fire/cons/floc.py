"""
Constants related with Fire location identification
"""

from __future__ import annotations

def floc_param() -> dict:
    """
    Fire location identification parameters read from a JSON file in the package
    folder.

    Returns
    -------
    dict
        Parameters.
    """

    import json as js
    import os

    fp = js.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'floc.json'
    ), 'r'))

    return fp

