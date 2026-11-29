"""
Convert between Excel and JSON files.
"""

from __future__ import annotations

import pandas as pd


def xls_to_json(xls: str, jsf: str, sheet: str | int | None = None) -> str:
    """
    Write an Excel sheet to a JSON file (``DataFrame.to_dict()`` layout:
    ``{column: {index: value}}``).

    Parameters
    ----------
    xls : str
        Excel file.
    jsf : str
        Output JSON file.
    sheet : str or int, optional
        Sheet; first sheet if omitted.

    Returns
    -------
    str
        ``jsf``.
    """

    from glass.rd import tbl_to_obj
    from glass.wt.js import dict_to_json

    df = tbl_to_obj(xls, sheet=sheet)

    d = df.to_dict()

    dict_to_json(d, jsf)

    return jsf


def json_to_xls(jsf: str, xls: str, sheet: str | None = None) -> str:
    """
    Write a JSON list of records to an Excel file.

    Parameters
    ----------
    jsf : str
        JSON file with a list of records.
    xls : str
        Output Excel file.
    sheet : str, optional
        Sheet name (``'data'`` if omitted).

    Returns
    -------
    str
        ``xls``.
    """

    from glass.wt import obj_to_tbl

    df = pd.read_json(jsf, orient='records')

    obj_to_tbl(
        df, xls,
        sheetsName='data' if not sheet else sheet
    )

    return xls
