"""
Read JSON files.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any



import json


def json_to_obj(j: str) -> Any:
    """
    Load a JSON file.

    Parameters
    ----------
    j : str
        Path to the JSON file.

    Returns
    -------
    Any
        Decoded content (usually a dict or list).
    """

    o = json.load(open(j, 'r'))

    return o

