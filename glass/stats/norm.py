"""
Variables normalization
"""

from __future__ import annotations


def norm_in_fc(shp: str, idcol: str, rules: dict[str, str], oscore: str, oshp: str) -> str:
    """
    Normalise attributes of a vector file following rules in an Excel table and
    sum them into a score.

    Parameters
    ----------
    shp : str
        Input vector file.
    idcol : str
        Id column kept in the output.
    rules : dict of {str: str}
        Where the rules are: ``file``, ``sheet`` and the names of the columns
        with the attribute (``shpcol``), the method (``method``: ``'range'`` or
        ``'max'``) and the goal direction (``goaldir``: ``'max'`` or ``'min'``).
        Example::

            {'file': 'rules.xlsx', 'sheet': 'v4', 'shpcol': 'coluna',
             'method': 'method', 'goaldir': 'goaldirection'}
    oscore : str
        Name of the score column (sum of normalised values).
    oshp : str
        Output vector file.

    Returns
    -------
    str
        ``oshp``.
    """

    from glass.rd     import tbl_to_obj
    from glass.rd.shp import shp_to_obj
    from glass.wt.shp import df_to_shp

    df_r = tbl_to_obj(rules['file'], sheet=rules['sheet'])

    shpdf = shp_to_obj(shp)

    resdf = shpdf[[idcol, 'geometry']]

    resdf[oscore] = 0

    for i, r in df_r.iterrows():
        col  = r[rules['shpcol']]
        meth = r[rules['method']]
        gdir = r[rules['goaldir']]

        if meth == 'range' and gdir == 'max':
            resdf[col] = (shpdf[col] - shpdf[col].min()) / (shpdf[col].max() - shpdf[col].min())

        elif meth == 'range' and gdir == 'min':
            resdf[col] = (shpdf[col].max() - shpdf[col]) / (shpdf[col].max() - shpdf[col].min())

        elif meth == 'max' and gdir == 'max':
            resdf[col] = shpdf[col] / shpdf[col].max()

        else:
            resdf[col] = 1 - (shpdf[col] / shpdf[col].max())

        resdf[oscore] = resdf[oscore] + resdf[col]
    
    df_to_shp(resdf, oshp)

    return oshp

