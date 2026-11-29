"""
Write JSON files.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


import json


def dict_to_json(d: dict | list, outjson: str) -> str:
    """
    Write a dict (or any JSON-serialisable object) to a JSON file.

    Parameters
    ----------
    d : dict or list
        Data to write (indented with 4 spaces).
    outjson : str
        Output file.

    Returns
    -------
    str
        ``outjson``.
    """

    with open(outjson, 'w') as jf:
        json.dump(d, jf, indent=4)

    return outjson


def df_to_json(df: pd.DataFrame, outjson: str) -> str:
    """
    Write a DataFrame to a JSON file as a list of records.

    Parameters
    ----------
    df : pandas.DataFrame
        Data to write.
    outjson : str
        Output file (UTF-8, non-ASCII characters kept).

    Returns
    -------
    str
        ``outjson``.
    """

    df.to_json(
        path_or_buf=outjson,
        orient='records', indent=2,
        force_ascii=False
    )

    return outjson

