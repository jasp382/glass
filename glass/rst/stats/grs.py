"""
GRASS GIS tools
"""

from __future__ import annotations


def count_regionshp(shps: list[str], ogrs: str, return_prob: bool | None = None, nnprob: int | None = None) -> str:
    """
    GRASS GIS raster counting how many of the input shapefiles cover each cell
    (optionally as a probability).

    Parameters
    ----------
    shps : list of str
        Shapefiles.
    ogrs : str
        Output GRASS raster.
    return_prob : bool, optional
        Divide the count by the number of files (or ``nnprob``).
    nnprob : int, optional
        Divisor for the probability.

    Returns
    -------
    str
        ``ogrs``.
    """

    from glass.it.shp        import shp_to_grs
    from glass.rst.alg       import grsrstcalc
    from glass.rst.rcls.grs  import null_to_value
    from glass.dtt.rst.torst import grsshp_to_grsrst

    # For each shape
    # Import it to GRASS GIS
    # Convert to Raster
    # Null to zero
    rsts = []
    for shp in shps:
        gshp = shp_to_grs(shp)
    
        rshp = grsshp_to_grsrst(gshp, 1, f'rst_{gshp}')
    
        null_to_value(rshp, 0)
    
        rsts.append(rshp)
    
    # Sum all rasters
    sumrst = " + ".join(rsts)
    deno = "" if not return_prob else \
        f" / {str(len(shps)) if not nnprob else str(nnprob)}.0"
    exp = f"({sumrst}){deno}"
    
    frst = grsrstcalc(exp, ogrs)

    return ogrs

