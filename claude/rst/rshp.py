"""
Reshape Raster Tools
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np



def rshp_to_data(in_arr: np.ndarray, ndval: int | float, left: float, cellx: float, top: float, celly: float) -> tuple[np.ndarray, float, float]:
    """
    Crop the rows and columns at the edges of an array that have only NoData.

    Parameters
    ----------
    in_arr : numpy.ndarray
        2D array.
    ndval : int or float
        NoData value.
    left : float
        Left coordinate.
    cellx : float
        Cell width.
    top : float
        Top coordinate.
    celly : float
        Cell height (negative).

    Returns
    -------
    tuple
        (cropped array, new left, new top).
    """

    import numpy as np

    X = in_arr.reshape((in_arr.shape[0] * in_arr.shape[1]))
    I = np.arange(X.shape[0])

    np.place(I, X == ndval, -1)
    I = I[I != -1]

    # Get Minimum and Maximum Row Indexes
    # considering the rows with cells with data
    i_row = I / in_arr.shape[0]
    i_row = i_row.astype(np.uint32)
    min_row, max_row = i_row.min(), i_row.max()

    # Get Minimum and Maximum Column Indexes
    i_col = I - (i_row * in_arr.shape[1])
    min_col, max_col = i_col.min(), i_col.max()

    # Get Clipped array
    clipnum = in_arr[min_row:max_row+1, min_col:max_col+1]

    # Get new left and new top
    new_left = left + (cellx * min_col)
    new_top  = top  + (celly * min_row)

    return clipnum, new_left, new_top

