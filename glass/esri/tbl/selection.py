"""
Arcpy tools for information/data extraction
"""

from __future__ import annotations

import arcpy


def sel_by_attr(inShp: str, sql: str, outShp: str | None = None) -> str:
    """
    Select features by attribute: write them to a new feature class (``Select``)
    or select them in the layer.

    Parameters
    ----------
    inShp : str
        Input layer.
    sql : str
        WHERE clause.
    outShp : str, optional
        Output feature class.

    Returns
    -------
    str
        ``outShp``, or the layer with the selection.
    """
    
    if outShp:
        arcpy.Select_analysis(inShp, outShp, sql)

        return outShp
    
    else:
        nlyr = arcpy.management.SelectLayerByAttribute(
            inShp, "NEW_SELECTION", sql
        )[0]

        return nlyr


def clear_sel(ilyr: str) -> str:
    """
    Clear the selection of a layer.

    Parameters
    ----------
    ilyr : str
        Layer.

    Returns
    -------
    str
        Layer.
    """

    nlyr = arcpy.management.SelectLayerByAttribute(
        ilyr, "CLEAR_SELECTION", None
    )[0]

    return nlyr

