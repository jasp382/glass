"""
OSM Classification tools
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


import joblib

from glass.rd import tbl_to_obj
from glass.wt import obj_to_tbl


def osmtext_to_model(txt_tbl: str, sheet: str | int | None, refcls: str, txtcol: str, omdl: str, ovec: str | None = None,
                     ntrees: int = 1000, smax: int | float | None = None, cweight: str | dict | None = None) -> tuple[str, str | None]:
    """
    Train a Random Forest on the TF-IDF of OSM tag texts and save the model and
    vectorizer.

    Parameters
    ----------
    txt_tbl : str
        Table with texts and classes.
    sheet : str, int or None
        Sheet.
    refcls : str
        Class column.
    txtcol : str
        Text column.
    omdl : str
        Output model file.
    ovec : str, optional
        Output vectorizer file.
    ntrees : int, default 1000
        Number of trees.
    smax : int or float, optional
        ``max_samples``.
    cweight : str or dict, optional
        ``class_weight``.

    Returns
    -------
    tuple
        (``omdl``, ``ovec``).
    """

    from sklearn.ensemble import RandomForestClassifier

    from glass.cls.txt import txt_to_num_representation

    txtdf = tbl_to_obj(txt_tbl, sheet=sheet)

    feat, tvect = txt_to_num_representation(
        txtdf, txtcol, 'english',
        returnTfiDf=True, osm_use_case=True
    )

    rf = RandomForestClassifier(
        n_estimators=ntrees, random_state=0,
        n_jobs=-1,
        bootstrap=True,
        max_samples=smax,
        class_weight=cweight
    )

    txtdf[refcls] = txtdf[refcls].astype(int)

    rf.fit(feat, txtdf[refcls])

    # Save model
    joblib.dump(rf, omdl)

    if ovec:
        joblib.dump(tvect, ovec)

    return omdl, ovec


def osmtext_class(tbl: str | pd.DataFrame, txtcol: str, model: str, tvec: str, out: str, sheet: str | int | None = None,
                  inputsAsFile: bool = True, outcol: str = 'class_res') -> str:
    """
    Classify OSM tag texts with a saved model and vectorizer.

    Parameters
    ----------
    tbl : str or pandas.DataFrame
        Table with texts.
    txtcol : str
        Text column.
    model : str
        Model file.
    tvec : str
        Vectorizer file.
    out : str
        Output table.
    sheet : str or int, optional
        Sheet.
    inputsAsFile : bool, default True
        Inputs are file paths.
    outcol : str, default 'class_res'
        Output class column.

    Returns
    -------
    str
        ``out``.
    """

    from joblib import load

    if inputsAsFile:
        cdf = tbl_to_obj(tbl, sheet=sheet)

        mdl, tv = load(model), load(tvec)
    
    else:
        cdf,  mdl, tv = tbl, model, tvec

    feat = tv.transform(cdf[txtcol])

    ypred = mdl.predict(feat)
    yprob = mdl.predict_proba(feat)
    yprob = yprob[:, 1]

    cdf.loc[:, outcol] = ypred
    cdf.loc[:, f'{outcol}_prob'] = yprob

    obj_to_tbl(cdf, out)

    return out

