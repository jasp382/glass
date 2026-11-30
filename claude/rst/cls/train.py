"""
Train Models
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


import joblib
import xarray as xr

import numpy as np

def extract_feat_values(row: pd.Series, cube: xr.DataArray) -> np.ndarray:
    """
    Values of a data cube at the location of a point (nearest cell).

    Parameters
    ----------
    row : pandas.Series
        Row with a point ``geometry``.
    cube : xarray.DataArray
        Cube with ``x`` and ``y`` dimensions.

    Returns
    -------
    numpy.ndarray
        Feature values.
    """
    featval = cube.sel(
        x=row.geometry.x, y=row.geometry.y,
        method="nearest"
    ).values

    return featval

def model_from_pointsample(featcube: str, points: str, refcol: str, outmdl: str, ntrees: int = 1000,
                           mxsamples: int | float | None = None, sample_dim: int = 100000,
                           pntlyr: str | None = None) -> str:
    """
    Train a Random Forest from a feature cube (Zarr) sampled at reference
    points.

    Parameters
    ----------
    featcube : str
        Zarr store with the features.
    points : str
        Point file with the reference classes.
    refcol : str
        Class column.
    outmdl : str
        Output model file.
    ntrees : int, default 1000
        Number of trees.
    mxsamples : int or float, optional
        ``max_samples``.
    sample_dim : int, default 100000
        Unused.
    pntlyr : str, optional
        Point layer.

    Returns
    -------
    str
        ``outmdl``.
    """

    from sklearn.ensemble     import RandomForestClassifier

    from glass.rd.shp import shp_to_obj

    sample_df = shp_to_obj(points, lyr=pntlyr)

    data_cube = xr.open_zarr(featcube)

    sample_df["featval"] = sample_df.apply(lambda row: extract_feat_values(row, data_cube), axis=1)

    X = np.vstack(sample_df["featval"].values)

    Y = sample_df[refcol].values

    # Train model
    clf = RandomForestClassifier(
        n_estimators=ntrees, random_state=42, n_jobs=-1,
        max_samples=mxsamples
    )

    clf.fit(X, Y)

    joblib.dump(clf, outmdl)

    return outmdl

