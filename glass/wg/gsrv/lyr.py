"""
GeoServer layers: list, publish (PostGIS tables, rasters) and delete.
"""

from __future__ import annotations

from typing import Any

from glass.wg.gsrv import items, rest


def _qname(layer: str, ws: str | None) -> str:
    """
    Qualified layer name (``ws:layer``) when a workspace is given.

    Parameters
    ----------
    layer : str
        Layer name.
    ws : str or None
        Workspace.

    Returns
    -------
    str
        Layer name.
    """

    return f'{ws}:{layer}' if ws and ':' not in layer else layer


def lst_lyr(ws: str | None = None) -> dict[str, Any]:
    """
    List the layers of GeoServer or of one workspace.

    Parameters
    ----------
    ws : str, optional
        Workspace; all layers if omitted.

    Returns
    -------
    dict
        Result; ``data`` is the list of layer names (``ws:name`` when
        listing all layers).
    """

    path = f'workspaces/{ws}/layers' if ws else 'layers'

    return rest(
        'GET', path, ok=(200,), headers={'Accept': 'application/json'},
        parse=lambda r: [l['name'] for l in items(r.json(), 'layers', 'layer')]
    )


def add_pglyr(tbl: str, ws: str, st: str, epsg: int | None = None,
              outepsg: int | None = None, title: str | None = None) -> dict[str, Any]:
    """
    Publish a PostGIS table (or view) of a data store as a layer.

    Parameters
    ----------
    tbl : str
        Table name (also used as layer name).
    ws : str
        Workspace.
    st : str
        PostGIS data store.
    epsg : int, optional
        EPSG code to declare for the data (``FORCE_DECLARED``). If omitted,
        GeoServer uses the SRID of the geometry column.
    outepsg : int, optional
        EPSG code to publish the layer in; data are reprojected
        (``REPROJECT_TO_DECLARED``).
    title : str, optional
        Layer title (``"Title <tbl>"`` if omitted).

    Returns
    -------
    dict
        Result; ``data`` is ``{"layer": "ws:tbl"}`` on success.
    """

    ft = {"name": tbl, "nativeName": tbl, "title": title or f"Title {tbl}"}

    if outepsg:
        ft.update({"srs": f"EPSG:{outepsg}", "projectionPolicy": "REPROJECT_TO_DECLARED"})

    elif epsg:
        ft.update({"srs": f"EPSG:{epsg}", "projectionPolicy": "FORCE_DECLARED"})

    return rest(
        'POST', f'workspaces/{ws}/datastores/{st}/featuretypes', ok=(201,),
        json={"featureType": ft}, parse=lambda r: {"layer": f'{ws}:{tbl}'}
    )


def pub_rst_lyr(layer: str, store: str, ws: str, epsg_code: int,
                native_name: str | None = None) -> dict[str, Any]:
    """
    Publish the raster of a coverage store as a layer.

    Parameters
    ----------
    layer : str
        Layer name.
    store : str
        Coverage store (see :func:`glass.wg.gsrv.st.add_rststore`).
    ws : str
        Workspace.
    epsg_code : int
        EPSG code of the raster.
    native_name : str, optional
        Name of the coverage inside the store; ``layer`` if omitted. For a
        GeoTIFF store it is the file name without extension.

    Returns
    -------
    dict
        Result; ``data`` is ``{"layer": layer}`` on success.
    """

    return rest(
        'POST', f'workspaces/{ws}/coveragestores/{store}/coverages', ok=(201,),
        json={"coverage": {
            "name": layer, "nativeName": native_name or layer, "title": layer,
            "srs": f"EPSG:{epsg_code}", "projectionPolicy": "FORCE_DECLARED"
        }},
        parse=lambda r: {"layer": layer}
    )


def del_lyr(lyr: str, ws: str | None = None, recurse: bool = False) -> dict[str, Any]:
    """
    Delete a layer (its store and data are kept).

    Parameters
    ----------
    lyr : str
        Layer name (``ws:name`` or ``name`` with ``ws``).
    ws : str, optional
        Workspace.
    recurse : bool, default False
        Also delete the styles used by the layer.

    Returns
    -------
    dict
        Result; ``data`` is None.
    """

    return rest('DELETE', f'layers/{_qname(lyr, ws)}', ok=(200,),
                params={'recurse': str(recurse).lower()})


def pgtbls_to_lyr(ws: str, dbname: str, tables: list[str],
                  styles: dict[str, list[str]], epsg: int | None = None) -> dict[str, Any]:
    """
    Publish PostGIS tables as layers of a new workspace, with styles.

    Creates (replaces) the workspace ``ws`` and a PostGIS store
    ``<ws>_db``, publishes each table and applies the styles.

    Parameters
    ----------
    ws : str
        Workspace to create.
    dbname : str
        Database name.
    tables : list of str
        Tables to publish.
    styles : dict of {str: list of str}
        SLD file -> tables that use it as default style. The style is named
        after the SLD file.
    epsg : int, optional
        EPSG code to declare for all tables (SRID of the tables if omitted).

    Returns
    -------
    dict
        Result of the first failing step, or ``status`` 1 with
        ``data = {"workspace", "store", "layers"}``.

    Examples
    --------
    >>> pgtbls_to_lyr('cos', 'gsrvcos', ['cos_18_l1', 'cos_18_l2'], {
    ...     '/data/sld/cos_18_l1.sld': ['cos_18_l1'],
    ...     '/data/sld/cos_18_l2.sld': ['cos_18_l2'],
    ... })
    """

    from glass.pys.oss import fprop
    from glass.wg.gsrv.st import add_pgstore
    from glass.wg.gsrv.sty import assign_style_to_layer, create_style
    from glass.wg.gsrv.ws import create_ws

    res = create_ws(ws, overwrite=True)
    if res["status"] != 1:
        return res

    store = f'{ws}_db'
    res = add_pgstore(dbname, ws, store)
    if res["status"] != 1:
        return res

    for t in tables:
        res = add_pglyr(t, ws, store, epsg=epsg)
        if res["status"] != 1:
            return res

    for sld, lyrs in styles.items():
        sn = fprop(sld, 'fn')

        res = create_style(sn, sld, overwrite=True)
        if res["status"] != 1:
            return res

        for l in lyrs:
            res = assign_style_to_layer(sn, l, ws=ws, default=True)
            if res["status"] != 1:
                return res

    return {"status": 1, "http": None,
            "data": {"workspace": ws, "store": store, "layers": list(tables)}}
