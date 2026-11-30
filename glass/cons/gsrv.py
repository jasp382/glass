"""
GeoServer Constants
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any


def con_gsrv() -> dict[str, Any]:
    """
    Return the GeoServer connection parameters (``con-geoserver.json``). See
    :mod:`glass.wg.gsrv` for the keys used.

    Returns
    -------
    dict
        Connection parameters.
    """

    import json, os

    return json.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'con-geoserver.json'
    ), 'r'))
