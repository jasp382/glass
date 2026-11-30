"""
Constants for MySQL API
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any


def con_mysql() -> dict[str, Any]:
    """
    Return the MySQL connection parameters (``con-mysql.json``).

    Returns
    -------
    dict
        Connection parameters.
    """

    import json, os

    return json.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'con-mysql.json'
    ), 'r'))
