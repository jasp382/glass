"""
GeoServer styles: list, create from SLD files, delete and assign to layers.
"""

from __future__ import annotations

import os
from typing import Any

from glass.wg.gsrv import items, rest


def _sld_mime(path: str) -> str:
    """
    Content type of a style file: SLD 1.0, SLD 1.1/SE 1.1 or a zip package (SLD
    plus images).

    Parameters
    ----------
    path : str
        Style file (``.sld`` or ``.zip``).

    Returns
    -------
    str
        MIME type.
    """

    if os.path.splitext(path)[1].lower() == '.zip':
        return 'application/zip'

    with open(path, 'rb') as f:
        head = f.read(4096).decode('utf-8', errors='ignore')

    if 'version="1.1.0"' in head or 'http://www.opengis.net/se' in head:
        return 'application/vnd.ogc.se+xml'

    return 'application/vnd.ogc.sld+xml'


def lst_styles(ws: str | None = None) -> dict[str, Any]:
    """
    List the styles of GeoServer (global) or of one workspace.

    Parameters
    ----------
    ws : str, optional
        Workspace; global styles if omitted.

    Returns
    -------
    dict
        Result; ``data`` is the list of style names.
    """

    path = f'workspaces/{ws}/styles' if ws else 'styles'

    return rest(
        'GET', path, ok=(200,), headers={'Accept': 'application/json'},
        parse=lambda r: [s['name'] for s in items(r.json(), 'styles', 'style')]
    )


def del_style(name: str, ws: str | None = None, purge: bool = True) -> dict[str, Any]:
    """
    Delete a style, removing it from the layers that use it.

    Parameters
    ----------
    name : str
        Style name.
    ws : str, optional
        Workspace of the style; global style if omitted.
    purge : bool, default True
        Also delete the SLD file from the data directory.

    Returns
    -------
    dict
        Result; ``data`` is None.
    """

    path = f'workspaces/{ws}/styles/{name}' if ws else f'styles/{name}'

    return rest('DELETE', path, ok=(200,),
                params={'recurse': 'true', 'purge': str(purge).lower()})


def create_style(name: str, sld: str, overwrite: bool | None = None,
                 forceZIP: bool | None = None, ws: str | None = None) -> dict[str, Any]:
    """
    Create a style from an SLD file.

    SLD 1.0, SLD 1.1/SE 1.1 and zip packages (SLD with images) are
    supported; the type is detected from the file.

    Parameters
    ----------
    name : str
        Style name.
    sld : str
        SLD file or zip package.
    overwrite : bool, optional
        If True and the style exists, delete it first.
    forceZIP : bool, optional
        Send the SLD inside a zip package (needed when it references local
        images placed next to it).
    ws : str, optional
        Create the style in a workspace instead of globally.

    Returns
    -------
    dict
        Result; ``data`` is ``{"style": name}`` on success.
    """

    import tempfile

    if overwrite:
        current = lst_styles(ws)

        if current["status"] != 1:
            return current

        if name in current["data"]:
            deleted = del_style(name, ws=ws)

            if deleted["status"] != 1:
                return deleted

    path = f'workspaces/{ws}/styles' if ws else 'styles'

    with tempfile.TemporaryDirectory() as tmp:
        if forceZIP and os.path.splitext(sld)[1].lower() != '.zip':
            from glass.pys.zzip import zip_files

            sld = zip_files([sld], os.path.join(
                tmp, f'{os.path.splitext(os.path.basename(sld))[0]}.zip'
            ))

        with open(sld, 'rb') as f:
            return rest(
                'POST', path, ok=(201,), data=f, params={'name': name},
                headers={'Content-type': _sld_mime(sld)},
                parse=lambda r: {"style": name}
            )


def create_style2(name: str, sld: str, overwrite: bool | None = None,
                  forceZIP: bool | None = None) -> dict[str, Any]:
    """
    Same as :func:`create_style` (kept for compatibility).

    Parameters
    ----------
    name, sld, overwrite, forceZIP
        See :func:`create_style`.

    Returns
    -------
    dict
        Result of :func:`create_style`.
    """

    return create_style(name, sld, overwrite=overwrite, forceZIP=forceZIP)


def assign_style_to_layer(style: str, layer: str, ws: str | None = None,
                          default: bool = False) -> dict[str, Any]:
    """
    Add a style to a layer.

    Parameters
    ----------
    style : str
        Style name (``ws:name`` for a workspace style).
    layer : str
        Layer name (``ws:name``, or ``name`` with ``ws``).
    ws : str, optional
        Workspace of the layer.
    default : bool, default False
        If True, make it the default style of the layer; otherwise add it to
        the alternative styles.

    Returns
    -------
    dict
        Result; ``data`` is ``{"style": style, "layer": layer}`` on success.
    """

    lyr = f'{ws}:{layer}' if ws and ':' not in layer else layer
    done = {"style": style, "layer": lyr}

    if default:
        return rest(
            'PUT', f'layers/{lyr}', ok=(200,),
            json={"layer": {"defaultStyle": {"name": style}}},
            parse=lambda r: done
        )

    return rest(
        'POST', f'layers/{lyr}/styles', ok=(200, 201),
        json={"style": {"name": style}}, parse=lambda r: done
    )


def add_style_to_layers_basename(style: str, basename: str,
                                 ws: str | None = None) -> list[dict[str, Any]]:
    """
    Add a style to all layers whose name contains a string.

    Parameters
    ----------
    style : str
        Style name.
    basename : str
        String searched in the layer names.
    ws : str, optional
        Search only the layers of this workspace.

    Returns
    -------
    list of dict
        One result per matching layer; a single failed listing result if the
        layers could not be listed.
    """

    from glass.wg.gsrv.lyr import lst_lyr

    layers = lst_lyr(ws)

    if layers["status"] != 1:
        return [layers]

    return [
        assign_style_to_layer(style, l, ws=ws)
        for l in layers["data"] if basename in l
    ]


def add_style_to_layers(layers: list[str], style: str,
                        ws: str | None = None) -> list[dict[str, Any]]:
    """
    Add a style to several layers.

    Parameters
    ----------
    layers : list of str
        Layer names.
    style : str
        Style name.
    ws : str, optional
        Workspace of the layers.

    Returns
    -------
    list of dict
        One result per layer.
    """

    return [assign_style_to_layer(style, l, ws=ws) for l in layers]
