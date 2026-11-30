"""
GLASSY Constants
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any


import json, os

def con_gsrv() -> dict[str, Any]:
    """
    Return the GeoServer connection parameters of the GLASSY application
    (``geoserver-glassy.json``).

    Returns
    -------
    dict
        Connection parameters.
    """

    return json.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'geoserver-glassy.json'
    ), 'r'))


def con_psql(db_set: str | None = 'default') -> dict[str, Any]:
    """
    Return a PostgreSQL connection profile of the GLASSY application (``psql-
    glassy.json``).

    Parameters
    ----------
    db_set : str, default 'default'
        Profile name; ``'default'`` is used if None or not found.

    Returns
    -------
    dict
        Connection parameters (``HOST``, ``PORT``, ``USER``, ``PASSWORD``, ...).
    """

    con_param = json.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'psql-glassy.json'
    ), 'r'))

    db_set = 'default' if db_set == None or \
        db_set not in con_param else db_set

    return con_param[db_set]


def rest_params() -> dict[str, Any]:
    """
    Return the parameters used to call the REST API of the GLASSY application
    (``rest-glassy.json``).

    Returns
    -------
    dict
        Content of the file.
    """

    v = json.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'rest-glassy.json'
    ), 'r'))

    return v

