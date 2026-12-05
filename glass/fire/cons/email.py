"""
Constants for operations with e-mails
"""

from __future__ import annotations

def con_email() -> dict:
    """
    E-mail settings read from ``con-email.json`` in the package folder.

    Returns
    -------
    dict
        Settings.
    """

    import json as js
    import os

    cp = js.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'con-email.json'
    ), 'r'))

    return cp

