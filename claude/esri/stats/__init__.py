"""
Data Statistics
"""

from __future__ import annotations

import arcpy

def summary(inTbl: str, outTbl: str, fields_stat: list[list[str]] | str) -> str:
    """
    Summary statistics (``Statistics``).

    Parameters
    ----------
    inTbl : str
        Input table.
    outTbl : str
        Output table.
    fields_stat : list or str
        ``[[field, stat], ...]`` with ``SUM``, ``MEAN``, ``MIN``, ``MAX``,
        ``RANGE``, ``STD``, ``COUNT``, ``FIRST``, ``LAST``.

    Returns
    -------
    str
        ``outTbl``.
    """
    
    arcpy.Statistics_analysis(
        in_table=inTbl, out_table=outTbl, 
        statistics_fields=fields_stat
    )
    
    return outTbl
