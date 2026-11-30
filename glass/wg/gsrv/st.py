"""
GeoServer stores: vector data stores (Shapefile, PostGIS) and raster
coverage stores.
"""

from __future__ import annotations

import os
from typing import Any

from glass.wg.gsrv import items, rest


def _file_url(path: str) -> str:
    """
    Return a path as a ``file:`` URL unless it already has a scheme.

    Parameters
    ----------
    path : str
        Path or URL.

    Returns
    -------
    str
        URL.
    """

    return path if '://' in path or path.startswith('file:') else f'file:{path}'


def lst_stores(work: str) -> dict[str, Any]:
    """
    List the data stores and coverage stores of a workspace.

    Parameters
    ----------
    work : str
        Workspace name.

    Returns
    -------
    dict
        Result; ``data`` is ``{"dataStores": [...], "coverageStores": [...]}``,
        each a list of ``{"name", "href"}`` dicts.
    """

    hdr = {'Accept': 'application/json'}

    ds = rest('GET', f'workspaces/{work}/datastores', ok=(200,), headers=hdr,
              parse=lambda r: items(r.json(), 'dataStores', 'dataStore'))

    if ds["status"] != 1:
        return ds

    cs = rest('GET', f'workspaces/{work}/coveragestores', ok=(200,), headers=hdr,
              parse=lambda r: items(r.json(), 'coverageStores', 'coverageStore'))

    if cs["status"] != 1:
        return cs

    return {
        "status": 1, "http": cs["http"],
        "data": {"dataStores": ds["data"], "coverageStores": cs["data"]}
    }


def lst_rststores(work: str) -> dict[str, Any]:
    """
    List the coverage (raster) stores of a workspace.

    Parameters
    ----------
    work : str
        Workspace name.

    Returns
    -------
    dict
        Result; ``data`` is a list of ``{"name", "href"}`` dicts.
    """

    return rest(
        'GET', f'workspaces/{work}/coveragestores', ok=(200,),
        headers={'Accept': 'application/json'},
        parse=lambda r: items(r.json(), 'coverageStores', 'coverageStore')
    )


def shp_to_store(shape: str, store_name: str, work: str,
                 force_declared: int | None = None,
                 configure: str = 'first') -> dict[str, Any]:
    """
    Upload a Shapefile to GeoServer, creating a data store and its layer.

    Parameters
    ----------
    shape : str
        Shapefile (``.shp``; its companion files are zipped together in a
        temporary folder) or a zip archive with the Shapefile.
    store_name : str
        Name of the data store (created if needed).
    work : str
        Workspace.
    force_declared : int, optional
        EPSG code declared for the layer; data are reprojected to it
        (``REPROJECT_TO_DECLARED``).
    configure : str, default 'first'
        Feature types to publish: ``'first'``, ``'all'`` or ``'none'``.

    Returns
    -------
    dict
        Result; ``data`` is ``{"store": store_name}`` on success.
    """

    import tempfile

    fn, ff = os.path.splitext(os.path.basename(shape))

    with tempfile.TemporaryDirectory() as tmp:
        if ff.lower() != '.zip':
            from glass.pys.oss import lst_ff
            from glass.pys.zzip import zip_files

            parts = [
                p for p in lst_ff(os.path.dirname(os.path.abspath(shape)), filename=fn)
                if not p.lower().endswith('.zip')
            ]

            zipf = zip_files(parts, os.path.join(tmp, f'{fn}.zip'))

        else:
            zipf = shape

        with open(zipf, 'rb') as f:
            res = rest(
                'PUT', f'workspaces/{work}/datastores/{store_name}/file.shp',
                ok=(200, 201), data=f, params={'configure': configure},
                headers={'Content-type': 'application/zip'},
                parse=lambda r: {"store": store_name}
            )

    if res["status"] != 1 or not force_declared:
        return res

    ft = rest(
        'PUT', f'workspaces/{work}/datastores/{store_name}/featuretypes/{fn}',
        ok=(200,), json={"featureType": {
            "srs": f"EPSG:{force_declared}",
            "projectionPolicy": "REPROJECT_TO_DECLARED"
        }}
    )

    return res if ft["status"] == 1 else ft


def add_rststore(raster: str, ws: str, st: str, rtype: str = 'GeoTIFF') -> dict[str, Any]:
    """
    Create a coverage store pointing to a raster file on the GeoServer
    machine.

    Publish its layer afterwards with :func:`glass.wg.gsrv.lyr.pub_rst_lyr`.

    Parameters
    ----------
    raster : str
        Path to the raster as seen by GeoServer (or a ``file:`` URL).
    ws : str
        Workspace.
    st : str
        Name of the new store.
    rtype : str, default 'GeoTIFF'
        Store type (``'GeoTIFF'``, ``'ImageMosaic'``, ``'WorldImage'``, ...).

    Returns
    -------
    dict
        Result; ``data`` is ``{"store": st}`` on success.
    """

    return rest(
        'POST', f'workspaces/{ws}/coveragestores', ok=(201,),
        json={"coverageStore": {
            "name": st, "type": rtype, "enabled": True,
            "workspace": {"name": ws}, "url": _file_url(raster)
        }},
        parse=lambda r: {"store": st}
    )


def add_pgstore(dbname: str, ws: str, store: str, schema: str = 'public',
                dbset: str = 'default') -> dict[str, Any]:
    """
    Create a PostGIS data store.

    Connection parameters come from ``glass/cons/con-postgresql.json``; the
    host must be reachable from the GeoServer machine.

    Parameters
    ----------
    dbname : str
        Database name.
    ws : str
        Workspace.
    store : str
        Name of the new store.
    schema : str, default 'public'
        Database schema.
    dbset : str, default 'default'
        Connection profile in ``glass/cons/con-postgresql.json``.

    Returns
    -------
    dict
        Result; ``data`` is ``{"store": store}`` on success.
    """

    from glass.cons.psql import con_psql

    db = con_psql(db_set=dbset)

    params = {
        "host": db["HOST"], "port": str(db["PORT"]), "database": dbname,
        "schema": schema, "user": db["USER"], "passwd": db["PASSWORD"],
        "dbtype": "postgis", "Expose primary keys": "true"
    }

    return rest(
        'POST', f'workspaces/{ws}/datastores', ok=(201,),
        json={"dataStore": {
            "name": store, "type": "PostGIS", "enabled": True,
            "workspace": {"name": ws},
            "connectionParameters": {
                "entry": [{"@key": k, "$": v} for k, v in params.items()]
            }
        }},
        parse=lambda r: {"store": store}
    )


def del_store(work: str, name: str, isrst: bool | None = None) -> dict[str, Any]:
    """
    Delete a store and its layers.

    Parameters
    ----------
    work : str
        Workspace.
    name : str
        Store name.
    isrst : bool, optional
        If True, ``name`` is a coverage (raster) store.

    Returns
    -------
    dict
        Result; ``data`` is None.
    """

    kind = 'coveragestores' if isrst else 'datastores'

    return rest('DELETE', f'workspaces/{work}/{kind}/{name}',
                ok=(200,), params={'recurse': 'true'})


def import_datafolder(path_folder: str, store_name: str, workspace: str) -> dict[str, Any]:
    """
    Publish all Shapefiles of a folder on the GeoServer machine in one
    data store (``external.shp``, ``configure=all``).

    Parameters
    ----------
    path_folder : str
        Folder as seen by GeoServer.
    store_name : str
        Name of the data store (created if needed).
    workspace : str
        Workspace.

    Returns
    -------
    dict
        Result; ``data`` is ``{"store": store_name}`` on success.
    """

    return rest(
        'PUT', f'workspaces/{workspace}/datastores/{store_name}/external.shp',
        ok=(200, 201), params={'configure': 'all'},
        data=_file_url(path_folder), headers={'Content-type': 'text/plain'},
        parse=lambda r: {"store": store_name}
    )
