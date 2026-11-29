"""
NumPy helpers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np


import numpy

def count_where(vector: np.ndarray, condition: np.ndarray) -> int:
    """
    Count the elements of an array that meet a condition.

    Parameters
    ----------
    vector : numpy.ndarray
        Input array.
    condition : numpy.ndarray
        Boolean array with the same shape as ``vector``.

    Returns
    -------
    int
        Number of elements where ``condition`` is True.
    """
    extraction = len(list(numpy.extract(condition, vector)))
    return extraction


def distance_line_point(lx1: float, ly1: float, lx2: float, ly2: float,
                        px: float, py: float) -> float:
    """
    Compute the distance between a point and the line through two points.

    Parameters
    ----------
    lx1, ly1 : float
        Coordinates of the first point of the line.
    lx2, ly2 : float
        Coordinates of the second point of the line.
    px, py : float
        Coordinates of the point.

    Returns
    -------
    float
        Perpendicular distance from the point to the (infinite) line.
    """
    
    import numpy as np
    
    p1 = np.array([lx1, ly1])
    p2 = np.array([lx2, ly2])
    p3 = np.array([px, py])
    
    distance = np.linalg.norm(
        np.cross(p2-p1, p1-p3))/np.linalg.norm(p2-p1)
    
    return distance


def get_minmax_fm_seq_values(a: np.ndarray) -> np.ndarray:
    """
    Return the first and last value of each run of consecutive integers.

    Parameters
    ----------
    a : numpy.ndarray
        Sorted 1-D array of integers.

    Returns
    -------
    numpy.ndarray
        Array of shape ``(n_runs, 2)`` with ``[min, max]`` for each run.

    Examples
    --------
    >>> get_minmax_fm_seq_values(np.array([1, 8, 9, 10, 11, 12, 13, 14, 15, 22, 23, 24, 25]))
    array([[ 1,  1],
           [ 8, 15],
           [22, 25]])
    """

    import numpy as np

    b = np.split(a, np.where(np.diff(a) != 1)[0]+1)

    min_b = np.array([[np.amin(_b)] for _b in b])
    max_b = np.array([[np.amax(_b)] for _b in b])

    return np.hstack((min_b, max_b))
