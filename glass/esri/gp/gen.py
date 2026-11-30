"""
Tools for Geometric Generalization
"""

from __future__ import annotations

import arcpy


def dissolve(inShp: str, outShp: str, fld: str | list[str], statistics: str | None = None, geomMultiPart: bool = True) -> tuple[str, object]:
    """
    Dissolve features (``Dissolve``).

    Parameters
    ----------
    inShp : str
        Input.
    outShp : str
        Output.
    fld : str or list of str
        Dissolve field(s).
    statistics : str, optional
        Statistics fields (e.g. ``'area SUM'``).
    geomMultiPart : bool, default True
        Allow multipart features.

    Returns
    -------
    tuple
        (``outShp``, ArcPy result).
    """
    
    MULTIPART = "MULTI_PART" if geomMultiPart else "SINGLE_PART"

    nlyr = arcpy.management.Dissolve(
        in_features=inShp, out_feature_class=outShp,
        dissolve_field=fld,
        statistics_fields=statistics,
        multi_part=MULTIPART
    )[0]
    
    return outShp, nlyr

