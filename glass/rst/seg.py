"""
Image segmentation tools
"""

from __future__ import annotations

def img_segment(bands: list[str], threshold: float, radius: float, output: str, method: str | None = None,
                ascmd: bool = True, seeds: str | None = None) -> str:
    """
    Image segmentation (GRASS ``i.segment``, minimum size 5).

    Parameters
    ----------
    bands : list of str
        GRASS rasters (group).
    threshold : float
        Similarity threshold (0-1).
    radius : float
        Spatial radius (mean shift).
    output : str
        Output GRASS raster.
    method : str, optional
        ``'region_growing'`` (default) or ``'mean_shift'``.
    ascmd : bool, default True
        Run as a shell command.
    seeds : str, optional
        Raster with seeds.

    Returns
    -------
    str
        ``output``.
    """

    method = method if method == 'region_growing'\
        or method == 'mean_shift' else 'region_growing'

    if not ascmd:
        from grass.pygrass.modules import Module

        m = Module(
            'i.segment', group=bands,
            output=output, method=method,
            threshold=threshold, radius=radius,
            minsize=5, seeds=seeds,
            overwrite=True, run_=False, quiet=True
        )

        m()
    
    else:
        from glass.pys import execmd

        _bands = ",".join(bands)
        seeds = '' if not seeds else f" seeds={seeds}"

        cmd = execmd((
            f"i.segment group={_bands} "
            f"output={output} method={method} "
            f"threshold={str(threshold)} radius={str(radius)} "
            f"minsize=5{seeds} --overwrite --quiet"
        ))
    
    return output
