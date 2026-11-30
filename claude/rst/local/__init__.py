"""
Local Tools
"""

from __future__ import annotations

import os

def combine(rsts: list[str], orst: str, api: str = "grass") -> str:
    """
    Combine rasters: one output value per unique combination of input values
    (``r.cross``).

    Parameters
    ----------
    rsts : list of str
        GRASS rasters.
    orst : str
        Output GRASS raster.
    api : str, default "grass"
        ``'grass'`` or ``'pygrass'``.

    Returns
    -------
    str
        ``orst``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """

    if api == "grass" or api == "pygrass":
        from glass.pys.oss  import fprop
        from glass.pys.tm   import now_as_str
        from glass.wenv.grs import grass_session

        # Create GRASS GIS Session
        ws, loc = os.path.dirname(orst), now_as_str(utc=True)

        gb = grass_session(ws, loc=loc, srs=rsts[0])

        from glass.it.rst        import grs_to_rst, rst_to_grs
        from glass.rst.local.grs import grs_combine, combine_table

        grst = [rst_to_grs(r) for r in rsts]

        # Combine Rasters
        cmb = grs_combine(grst, fprop(orst, 'fn'), api=api)

        # Get Combine table
        cmbtxt = os.path.join(ws, loc, f'{cmb}.txt')
        ct = combine_table(cmb, grst, os.path.join(
            ws, f'{cmb}.xlsx'
        ), out_txt=cmbtxt)

        # Export Raster
        grs_to_rst(
            cmb, orst, dtype="Int32",
            as_cmd=True if api == 'grass' else None
        )
    
    else:
        raise ValueError(f"API {api} is not available")
    
    return orst

