"""
Properties of the current GRASS GIS session.
"""

from __future__ import annotations


def list_raster() -> list[str]:
    """
    List the rasters of the current GRASS GIS mapset (``g.list type=raster``).

    Must run inside a GRASS session (see :func:`glass.wenv.grs.grass_session`).

    Returns
    -------
    list of str
        Raster names.
    """

    import subprocess

    from grass.pygrass.modules import Module

    listcmd = Module(
        "g.list",  type='raster',
        run_=False, quiet=True, stdout_=subprocess.PIPE
    )

    listcmd()

    output = listcmd.outputs.stdout

    return output[:-2].split('\n')

