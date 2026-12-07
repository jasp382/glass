"""
OSM tags to tabular features (alternative to tags_to_text)

Each reference object becomes a dict of numeric features, e.g.
``{'P|landuse=residential|cov': 0.62, 'L|highway=service|dens': 41.3,
'N|amenity=school|n': 1, 'ctx|area_ha': 3.2}``. The dicts are turned into a
sparse matrix with sklearn's DictVectorizer.

Feature names
-------------
``<geom>|<key>=<value>|<measure>``

geom: P (polygons), L (lines), N (points), osm (OSM summary of the object),
ctx (geographic context, computed beforehand in ArcGIS Pro with
ctx_vars_arcpy.py and joined by object id).

measures
    P ... cov     share of the object covered by the tag (union of the tag
                  polygons inside the object / object area, 0-1)
    P ... inside  share of the OSM polygons with the tag that falls inside the
                  object (area-weighted, 0-1). Needs an OSM id column
    P ... w       cov x inside (weight AR x OR)
    L ... dens    length of the tag lines inside the object per hectare (m/ha)
    N ... n       number of points with the tag
    N ... dens    points per hectare

Key-level aggregates (``<key>=*``) are also written for every measure.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd
    import geopandas as gpd


GEOM_CODE = {'polygons': 'P', 'lines': 'L', 'points': 'N'}


def _tags_long(gdf: gpd.GeoDataFrame, tags: list[str], fkcol: str, idcol: str | None,
               excludebuildyes: bool = False) -> gpd.GeoDataFrame:
    """
    Wide OSM layer (one column per key) to long format: one row per
    feature and tag, with columns ``fk``, ``osmid``, ``key``, ``kv`` and
    ``geometry``.
    """

    import pandas as pd
    import geopandas as gpd

    keys = [t for t in tags if t in gdf.columns]
    cols = [fkcol] + ([idcol] if idcol else []) + keys + ['geometry']

    g = gdf[cols].copy()
    g['_rid'] = range(len(g))

    long = g.melt(
        id_vars=[fkcol, '_rid'] + ([idcol] if idcol else []),
        value_vars=keys, var_name='key', value_name='value'
    )
    long = long[long['value'].notna()]
    long['value'] = long['value'].astype(str).str.strip()
    long = long[long['value'] != '']

    # Multi-valued tags (a;b) count for each value
    long['value'] = long['value'].str.split(';')
    long = long.explode('value')
    long['value'] = long['value'].str.strip().str.lower()
    long = long[long['value'] != '']

    long['kv'] = long['key'] + '=' + long['value']

    if excludebuildyes:
        long = long[long['kv'] != 'building=yes']

    long = long.merge(g[['_rid', 'geometry']], on='_rid', how='left')
    long = gpd.GeoDataFrame(long, geometry='geometry', crs=gdf.crs)

    long = long.rename(columns={fkcol: 'fk'})
    if idcol:
        long = long.rename(columns={idcol: 'osmid'})
    else:
        long['osmid'] = long['_rid']

    return long.drop(columns=['value'])


def _poly_measures(long: gpd.GeoDataFrame, objarea: pd.Series, inside: bool) -> pd.DataFrame:
    """
    cov, inside and w for polygons. Returns long table (fk, feat, value).
    """

    import pandas as pd

    out = []

    for level in ('kv', 'key'):
        lab = long[level] if level == 'kv' else long['key'] + '=*'
        g = long.assign(lab=lab)

        # cov: union of the polygons with the tag (avoids double counting
        # of overlapping polygons)
        diss = g[['fk', 'lab', 'geometry']].dissolve(by=['fk', 'lab'])
        cov = (diss.geometry.area / objarea.reindex(
            diss.index.get_level_values('fk')).values).clip(upper=1)
        cov = cov.rename('value').reset_index()
        cov['feat'] = 'P|' + cov['lab'] + '|cov'
        out.append(cov[['fk', 'feat', 'value']])

        if inside:
            # Pieces are clipped to the objects and the objects tile the study
            # area: the total area of an OSM polygon is the sum of its pieces
            g['parea'] = g.geometry.area
            tot = g.groupby('osmid')['parea'].transform('sum')
            g['share'] = (g['parea'] / tot).where(tot > 0, 0)

            # area-weighted mean of the share of each polygon inside the object
            g['wshare'] = g['share'] * g['parea']
            agg = g.groupby(['fk', 'lab'])[['wshare', 'parea']].sum()
            ins = (agg['wshare'] / agg['parea']).rename('value').reset_index()
            ins['feat'] = 'P|' + ins['lab'] + '|inside'
            out.append(ins[['fk', 'feat', 'value']])

            w = cov.merge(ins, on=['fk', 'lab'], suffixes=('_c', '_i'))
            w['value'] = w['value_c'] * w['value_i']
            w['feat'] = 'P|' + w['lab'] + '|w'
            out.append(w[['fk', 'feat', 'value']])

    return pd.concat(out, ignore_index=True)


def _line_measures(long: gpd.GeoDataFrame, objarea: pd.Series) -> pd.DataFrame:
    import pandas as pd

    long = long.assign(len_m=long.geometry.length)
    out = []
    for level in ('kv', 'key'):
        lab = long[level] if level == 'kv' else long['key'] + '=*'
        s = long.assign(lab=lab).groupby(['fk', 'lab'])['len_m'].sum().reset_index()
        s['value'] = s['len_m'] / (objarea.reindex(s['fk']).values / 10000)
        s['feat'] = 'L|' + s['lab'] + '|dens'
        out.append(s[['fk', 'feat', 'value']])
    return pd.concat(out, ignore_index=True)


def _point_measures(long: gpd.GeoDataFrame, objarea: pd.Series) -> pd.DataFrame:
    import pandas as pd

    out = []
    for level in ('kv', 'key'):
        lab = long[level] if level == 'kv' else long['key'] + '=*'
        s = long.assign(lab=lab).groupby(['fk', 'lab']).size().rename('n').reset_index()
        n = s.assign(value=s['n'], feat='N|' + s['lab'] + '|n')
        d = s.assign(value=s['n'] / (objarea.reindex(s['fk']).values / 10000),
                     feat='N|' + s['lab'] + '|dens')
        out += [n[['fk', 'feat', 'value']], d[['fk', 'feat', 'value']]]
    return pd.concat(out, ignore_index=True)


def tags_to_features(ref_objs: dict, osm_data: dict[str, dict], tags: list[str], out: str,
                     excludebuildyes: bool = False, ctx_table: str | None = None) -> str:
    """
    Compute tabular OSM features for each reference object and write them as
    a long table (pk, feat, value) plus the object table.

    Parameters
    ----------
    ref_objs : dict
        ``{'path', 'pkcol', 'refclass', 'groupcol'}``. ``refclass`` and
        ``groupcol`` (e.g. FUA or municipality, for spatial cross-validation)
        are optional.
    osm_data : dict
        ``'polygons'``, ``'lines'``, ``'points'`` -> ``{'path', 'fkcol',
        'idcol'}``. Layers already intersected with the objects (one piece per
        object, as used by tags_to_text). ``idcol`` is the OSM id (optional;
        without it the ``inside`` and ``w`` measures are not computed).
    tags : list of str
        OSM keys to use.
    out : str
        Output file (.parquet recommended; .csv also works). The object table
        is written next to it with the suffix ``_objs``.
    excludebuildyes : bool, default False
        Ignore ``building=yes``.
    ctx_table : str, optional
        Context variables per object (output of ctx_vars_arcpy.py: .csv,
        .parquet, .xlsx or a geodatabase table ``path.gdb/table``). The
        columns become ``ctx|<column>`` features. Can also be joined later with
        :func:`add_ctx`.

    Returns
    -------
    str
        ``out``.
    """

    import os
    import pandas as pd

    from glass.rd.shp import shp_to_obj

    pk = ref_objs['pkcol']

    obj = shp_to_obj(ref_objs['path'])
    obj = obj.set_index(pk)
    objarea = obj.geometry.area

    parts = []
    longs = {}

    for k, d in osm_data.items():
        gdf = shp_to_obj(d['path'])
        long = _tags_long(gdf, tags, d['fkcol'], d.get('idcol'), excludebuildyes)
        long = long[long['fk'].isin(objarea.index)]
        longs[k] = long

        if k == 'polygons':
            parts.append(_poly_measures(long, objarea, inside=bool(d.get('idcol'))))
        elif k == 'lines':
            parts.append(_line_measures(long, objarea))
        else:
            parts.append(_point_measures(long, objarea))

    feats = pd.concat(parts, ignore_index=True)

    # ---- OSM summary of the object (tag-derived, not geographic context)
    ntags = pd.concat([l[['fk', 'kv']] for l in longs.values()]).groupby('fk')['kv'].nunique()
    ctxl = ntags.rename('value').reset_index()
    ctxl['feat'] = 'osm|n_tags'

    # ---- Geographic context computed beforehand (ArcGIS Pro)
    if ctx_table:
        cl = read_ctx(ctx_table, pk).rename(columns={pk: 'fk'})
        cl = cl[cl['fk'].isin(objarea.index)]
        ctxl = pd.concat([ctxl, cl], ignore_index=True)

    feats = pd.concat([feats, ctxl], ignore_index=True).rename(columns={'fk': pk})
    feats = feats[feats['value'] != 0]

    # ---- Object table (class, group, has OSM data)
    keep = [c for c in (ref_objs.get('refclass'), ref_objs.get('groupcol')) if c]
    objs = obj[keep].copy()
    objs['has_osm'] = objs.index.isin(ntags.index)
    objs = objs.reset_index()

    base, ext = os.path.splitext(out)
    if ext == '.parquet':
        feats.to_parquet(out, index=False)
        objs.to_parquet(f'{base}_objs{ext}', index=False)
    else:
        feats.to_csv(out, index=False)
        objs.to_csv(f'{base}_objs{ext}', index=False)

    return out


def read_ctx(ctx_table: str, pk: str) -> pd.DataFrame:
    """
    Read the context table (wide: pk + variables) and return it in long
    format (pk, feat, value) with features named ``ctx|<variable>``.
    """

    import os
    import pandas as pd

    low = ctx_table.lower()
    if low.endswith('.parquet'):
        df = pd.read_parquet(ctx_table)
    elif low.endswith('.csv'):
        df = pd.read_csv(ctx_table)
    elif low.endswith(('.xlsx', '.xls')):
        df = pd.read_excel(ctx_table)
    elif '.gdb' in low:
        import pyogrio
        gdb, lyr = os.path.split(ctx_table)
        df = pyogrio.read_dataframe(gdb, layer=lyr, read_geometry=False)
    else:
        raise ValueError(f'Unknown format: {ctx_table}')

    df = df.rename(columns={c: pk for c in df.columns if c.lower() == pk.lower()})
    num = [c for c in df.columns if c != pk and pd.api.types.is_numeric_dtype(df[c])]
    long = df[[pk] + num].melt(id_vars=pk, var_name='feat', value_name='value')
    long['feat'] = 'ctx|' + long['feat']

    return long


def add_ctx(feats: pd.DataFrame, ctx_table: str, pk: str, replace: bool = True) -> pd.DataFrame:
    """
    Join context variables to a long feature table (e.g. to test several
    context tables with the same tag features).
    """

    import pandas as pd

    if replace:
        feats = feats[~feats['feat'].str.startswith('ctx|')]
    cl = read_ctx(ctx_table, pk)
    cl = cl[cl[pk].isin(set(feats[pk]))]

    return pd.concat([feats, cl[cl['value'] != 0]], ignore_index=True)


# ---------------------------------------------------------------------------
# Long table -> feature matrix
# ---------------------------------------------------------------------------

REPRESENTATIONS = {
    # name: (measures kept for P, L, N; transform)
    'cov':        ({'cov'}, {'dens'}, {'n'}, None),
    'binary':     ({'cov'}, {'dens'}, {'n'}, 'binary'),
    'cov_inside': ({'cov', 'inside'}, {'dens'}, {'n'}, None),
    'weight':     ({'w'}, {'dens'}, {'n'}, None),
    'all':        ({'cov', 'inside', 'w'}, {'dens'}, {'n', 'dens'}, None),
}


def features_to_matrix(feats: pd.DataFrame, pk: str, ids: list | None = None, rep: str = 'cov',
                       kv: bool = True, keylevel: bool = True, ctx: bool = True,
                       min_objs: int = 5, vectorizer=None):
    """
    Build the sparse matrix for one representation.

    Parameters
    ----------
    feats : pandas.DataFrame
        Long table from :func:`tags_to_features`.
    pk : str
        Object id column.
    ids : list, optional
        Object ids (row order). Objects without features get an empty row.
    rep : str, default 'cov'
        One of ``REPRESENTATIONS``.
    kv, keylevel, ctx : bool
        Keep key=value features, key=* aggregates, context features
        (``ctx|`` and ``osm|``).
    min_objs : int, default 5
        Drop features present in fewer objects (only when fitting).
    vectorizer : DictVectorizer, optional
        Already fitted vectorizer (apply mode, e.g. new area with OSM only).

    Returns
    -------
    tuple
        (X sparse matrix, ids, fitted DictVectorizer).
    """

    from sklearn.feature_extraction import DictVectorizer

    mp, ml, mn, tr = REPRESENTATIONS[rep]

    f = feats.copy()
    parts = f['feat'].str.split('|', n=2, expand=True)
    f['g'], f['lab'], f['m'] = parts[0], parts[1], parts[2]

    keep = ((f['g'] == 'P') & f['m'].isin(mp)) | ((f['g'] == 'L') & f['m'].isin(ml)) | \
           ((f['g'] == 'N') & f['m'].isin(mn))
    isctx = f['g'].isin(['ctx', 'osm'])
    if ctx:
        keep |= isctx
    if not kv:
        keep &= ~(~isctx & ~f['lab'].fillna('').str.endswith('=*'))
    if not keylevel:
        keep &= ~f['lab'].fillna('').str.endswith('=*')
    f = f[keep]

    if tr == 'binary':
        f.loc[~f['g'].isin(['ctx', 'osm']), 'value'] = 1.0

    if vectorizer is None and min_objs > 1:
        n = f.groupby('feat')[pk].nunique()
        f = f[f['feat'].isin(n[n >= min_objs].index) | f['g'].isin(['ctx', 'osm'])]

    d = f.groupby(pk).apply(lambda x: dict(zip(x['feat'], x['value'])), include_groups=False)
    if ids is None:
        ids = list(d.index)
    rows = [d.get(i, {}) for i in ids]

    if vectorizer is None:
        vectorizer = DictVectorizer(sparse=True)
        X = vectorizer.fit_transform(rows)
    else:
        X = vectorizer.transform(rows)

    return X, ids, vectorizer
