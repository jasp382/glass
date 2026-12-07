"""
Compare OSM feature representations and models (cross-validation)
"""

from __future__ import annotations


def compare_representations(feats: str, objs: str, pk: str, refclass: str, out: str,
                            groupcol: str | None = None, reps: list[str] | None = None,
                            models: list[str] | None = None, nfolds: int = 5,
                            only_with_osm: bool = True, min_objs: int = 5,
                            ntrees: int = 500, ctx_table: str | None = None,
                            with_ctx: list[bool] | None = None) -> str:
    """
    Cross-validate every representation x model and write a results table.

    With ``groupcol`` (FUA, municipality...) the folds are spatial
    (GroupKFold): no area is in training and test at the same time, which is
    the situation of the final application (area with OSM only). Without it,
    StratifiedKFold.

    Parameters
    ----------
    feats, objs : str
        Files written by :func:`glass.ete.autosmcls.feat.tags_to_features`.
    pk : str
        Object id column.
    refclass : str
        Class column (binary 0/1 or multiclass).
    out : str
        Output table (.xlsx or .csv).
    groupcol : str, optional
        Column for spatial folds.
    reps : list of str, optional
        Representations (default: all in ``REPRESENTATIONS``).
    models : list of str, optional
        ``'rf'`` (RandomForest), ``'et'`` (ExtraTrees), ``'hgb'``
        (HistGradientBoosting). Default: ``['rf', 'hgb']``.
    nfolds : int, default 5
    only_with_osm : bool, default True
        Use only objects with OSM data.
    min_objs : int, default 5
        Minimum number of objects per feature.
    ntrees : int, default 500
    ctx_table : str, optional
        Context table (ctx_vars_arcpy.py). Replaces the ``ctx|`` features of
        ``feats``. Useful to compare context tables (e.g. OSM vs Microsoft
        buildings) with the same tag features.
    with_ctx : list of bool, optional
        Run each combination with and/or without context features.
        Default ``[True, False]`` (measures the contribution of the context).

    Returns
    -------
    str
        ``out``.
    """

    import os
    import time
    import numpy as np
    import pandas as pd
    from sklearn.base import clone
    from sklearn.ensemble import (RandomForestClassifier, ExtraTreesClassifier,
                                  HistGradientBoostingClassifier)
    from sklearn.metrics import accuracy_score, f1_score, cohen_kappa_score, roc_auc_score
    from sklearn.model_selection import StratifiedKFold, GroupKFold

    from glass.ete.autosmcls.feat import REPRESENTATIONS, features_to_matrix, add_ctx

    rd = (lambda f: pd.read_parquet(f)) if feats.endswith('.parquet') else pd.read_csv
    F, O = rd(feats), rd(objs)

    if ctx_table:
        F = add_ctx(F, ctx_table, pk)
    with_ctx = with_ctx if with_ctx is not None else [True, False]

    if only_with_osm and 'has_osm' in O.columns:
        O = O[O['has_osm'].astype(bool)]
    O = O[O[refclass].notna()].reset_index(drop=True)

    y = O[refclass].astype(int).values
    ids = list(O[pk])
    binary = len(np.unique(y)) == 2

    reps = reps or list(REPRESENTATIONS)
    models = models or ['rf', 'hgb']

    MODELS = {
        'rf': RandomForestClassifier(n_estimators=ntrees, n_jobs=-1, random_state=0,
                                     class_weight='balanced'),
        'et': ExtraTreesClassifier(n_estimators=ntrees, n_jobs=-1, random_state=0,
                                   class_weight='balanced'),
        'hgb': HistGradientBoostingClassifier(max_iter=500, learning_rate=0.05,
                                              early_stopping=True, random_state=0,
                                              class_weight='balanced'),
    }

    if groupcol:
        cv = GroupKFold(n_splits=nfolds)
        splits = list(cv.split(ids, y, O[groupcol]))
    else:
        cv = StratifiedKFold(n_splits=nfolds, shuffle=True, random_state=0)
        splits = list(cv.split(ids, y))

    res = []
    combos = [(r, m, c) for r in reps for m in models for c in with_ctx]
    for rep, mname, usectx in combos:
        if True:
            t0 = time.time()
            sc = {'OA': [], 'F1': [], 'kappa': [], 'AUC': []}
            nfeat = []
            for tr, te in splits:
                # the vectorizer is fitted on the training fold only
                Ftr = F[F[pk].isin(set(O[pk].iloc[tr]))]
                Xtr, _, vec = features_to_matrix(Ftr, pk, [ids[i] for i in tr], rep=rep,
                                                 ctx=usectx, min_objs=min_objs)
                Xte, _, _ = features_to_matrix(F[F[pk].isin(set(O[pk].iloc[te]))], pk,
                                               [ids[i] for i in te], rep=rep, ctx=usectx,
                                               vectorizer=vec)
                nfeat.append(Xtr.shape[1])

                m = clone(MODELS[mname])
                if mname == 'hgb':
                    Xtr, Xte = Xtr.toarray(), Xte.toarray()
                m.fit(Xtr, y[tr])
                p = m.predict(Xte)

                sc['OA'].append(accuracy_score(y[te], p))
                sc['F1'].append(f1_score(y[te], p, average='binary' if binary else 'macro'))
                sc['kappa'].append(cohen_kappa_score(y[te], p))
                if binary and len(np.unique(y[te])) == 2:
                    sc['AUC'].append(roc_auc_score(y[te], m.predict_proba(Xte)[:, 1]))

            row = {'representation': rep, 'model': mname, 'context': usectx,
                   'cv': 'spatial' if groupcol else 'random',
                   'n_obj': len(ids), 'n_feat': int(np.mean(nfeat))}
            for k, v in sc.items():
                if v:
                    row[k], row[f'{k}_sd'] = np.mean(v), np.std(v)
            row['sec'] = round(time.time() - t0)
            res.append(row)
            print(row, flush=True)

    df = pd.DataFrame(res).sort_values('F1', ascending=False)
    if out.endswith('.csv'):
        df.to_csv(out, index=False)
    else:
        df.to_excel(out, index=False)

    return out
