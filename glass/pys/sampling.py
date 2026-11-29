"""
Random sampling of raster cells held in NumPy arrays.
"""

from __future__ import annotations

import numpy as np


def split_binparray_randomly(
    rnum: np.ndarray, nd: int, rshp: tuple[int, ...], proportion: float | dict,
    min_sample: int | None = None, absvals: bool | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """
    Randomly split the cells of a class raster into a sample and the rest.

    For each class value, a random set of cells is selected (stratified
    sampling). Selected cells go to the first output array, the others to the
    second one. Typical use: split reference data into training and validation
    sets.

    Parameters
    ----------
    rnum : numpy.ndarray
        Flattened (1-D) array of non-negative integer class values.
    nd : int
        NoData value; these cells are ignored and kept as NoData in both outputs.
    rshp : tuple of int
        Shape used to reshape both outputs (usually the original raster shape).
    proportion : float or dict
        If ``absvals`` is falsy, percentage (0-100) of cells to select from each
        class. If ``absvals`` is True, dict ``{class_value: n_cells}``.
    min_sample : int, optional
        Classes with this number of cells or fewer are skipped.
    absvals : bool, optional
        If True, ``proportion`` gives absolute numbers of cells per class.

    Returns
    -------
    selected : numpy.ndarray
        Array with the selected cells (other cells set to ``nd``).
    not_selected : numpy.ndarray
        Array with the remaining cells (other cells set to ``nd``).
    """

    # Produce random samples for each value in inrst
    # Proportion of cells to select will be equal to proportion input

    # Get values
    val = np.unique(rnum)

    # Remove NoData
    if nd in val:
        val = val[val != nd]

    # Get absolute frequencies of all values in inrst
    rst_no_nd = rnum[rnum != nd]
    freq = np.bincount(rst_no_nd)
    freq = freq[freq != 0]

    if min_sample:
        val  = val[freq > min_sample]
        freq = freq[freq > min_sample]

    # Get number of cells to be selected for each value
    # Mantain indicated proportion
    if not absvals:
        ncells_byval = [int(round(v * proportion / 100.0, 0)) for v in freq]
    else:
        ncells_byval = [int(proportion[v]) for v in val if v in proportion]

    # Get index array
    idxref = np.arange(rnum.size)

    # Get array for each value
    # The values of new array will be the index
    vidx = [idxref[rnum == v] for v in val]

    # Get indicies of the cells to be extracted
    # Do it randomly
    rnd_num = [np.random.choice(
        vidx[i], size=ncells_byval[i],
        replace=False
    ) for i in range(len(ncells_byval))]

    # Create result
    res  = np.full(rnum.shape, fill_value=nd, dtype=rnum.dtype)
    nres = np.full(rnum.shape, fill_value=nd, dtype=rnum.dtype)

    # Place selected cells in the result array
    for v in range(val.shape[0]):
        np.place(res, np.isin(idxref, rnd_num[v]), val[v])
    
    # Get not selected cells
    np.copyto(nres, rnum, where=res == nd)

    # Place NoData
    np.place(res, rnum == nd, nd)
    #np.place(res, res == 0, nd)
    np.place(nres, rnum == nd, nd)
    #np.place(nres, nres == 0, nd)

    # Reshape
    res  = res.reshape(rshp)
    nres = nres.reshape(rshp)

    return res, nres

