"""
GeoServer workspaces.
"""

from __future__ import annotations

from typing import Any

from glass.wg.gsrv import items, rest


def lst_ws() -> dict[str, Any]:
    """
    List the workspaces of GeoServer.

    Returns
    -------
    dict
        Result; ``data`` is the list of workspace names.
    """

    return rest(
        'GET', 'workspaces', ok=(200,),
        headers={'Accept': 'application/json'},
        parse=lambda r: [w['name'] for w in items(r.json(), 'workspaces', 'workspace')]
    )


def del_ws(name: str) -> dict[str, Any]:
    """
    Delete a workspace and everything in it (stores, layers, styles).

    Parameters
    ----------
    name : str
        Workspace name.

    Returns
    -------
    dict
        Result; ``data`` is None.
    """

    return rest('DELETE', f'workspaces/{name}', ok=(200,), params={'recurse': 'true'})


def create_ws(name: str, overwrite: bool = True) -> dict[str, Any]:
    """
    Create a workspace.

    Parameters
    ----------
    name : str
        Workspace name.
    overwrite : bool, default True
        If True and the workspace exists, delete it (with its content)
        first. If False and it exists, nothing is changed and ``status`` is 0.

    Returns
    -------
    dict
        Result; ``data`` is ``{"workspace": name}`` on success.
    """

    current = lst_ws()

    if current["status"] != 1:
        return current

    if name in current["data"]:
        if not overwrite:
            return {"status": 0, "http": None, "data": f"Workspace {name} already exists"}

        deleted = del_ws(name)

        if deleted["status"] != 1:
            return deleted

    return rest(
        'POST', 'workspaces', ok=(201,),
        json={'workspace': {'name': name}},
        parse=lambda r: {"workspace": name}
    )
