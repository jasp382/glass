"""
Methods to classify data using intervals
"""

from __future__ import annotations


"""
Calculate inverval breaks considering a datasample
"""

def _get_equal_int_(__max: float, __min: float, breakNumb: int) -> list[float]:
    """
    Break values for equal intervals.

    Parameters
    ----------
    __max : float
        Maximum.
    __min : float
        Minimum.
    breakNumb : int
        Number of intervals.

    Returns
    -------
    list of float
        Breaks (including the minimum and maximum).
    """
    
    int_break = (__max - __min) / float(breakNumb)

    breaks = []
    for i in range(breakNumb + 1):
        if i == 0:
            breaks.append(__min)
        elif i == breakNumb:
            breaks.append(__max)
        else:
            breaks.append(breaks[i-1] + int_break)

    return breaks

