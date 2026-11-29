"""
Estimate Dask chunk sizes for satellite image stacks.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd


def find_chunksize(roidf: gpd.GeoDataFrame, nbands: int, bytes_per_px: int, nscenes: int,
                   res: float = 10, ram_gb: float = 16, target_mb: float = 150) -> tuple[int, int, int, int]:
    """
    Estimate a ``(time, band, y, x)`` chunk size for a STAC/stackstac image
    stack so that each chunk takes about ``target_mb`` of memory.

    All bands go in the same chunk. The spatial size is a multiple of 256
    pixels (limited to the size of the area of interest), and as many scenes
    as still fit the budget are grouped along time. The budget per chunk is
    ``target_mb``, capped at 1/8 of ``ram_gb`` so that a worker can hold
    several chunks at once.

    Parameters
    ----------
    roidf : geopandas.GeoDataFrame
        Area of interest. Geographic coordinates (e.g. EPSG:4326) are
        projected to the local UTM zone to measure it.
    nbands : int
        Number of bands (e.g. 3 for B02, B03, B04).
    bytes_per_px : int
        Bytes per pixel (2 for ``uint16``, 4 for ``float32``).
    nscenes : int
        Number of scenes (time steps) in the stack.
    res : float, default 10
        Pixel size in metres.
    ram_gb : float, default 16
        RAM available per Dask worker, in GB.
    target_mb : float, default 150
        Target memory per chunk, in MB (50-250 MB is typical).

    Returns
    -------
    tuple of int
        Chunk size ``(time, band, y, x)``.
    """

    # 1) pixels of roi (measured in metres)
    if roidf.crs is not None and roidf.crs.is_geographic:
        roidf = roidf.to_crs(roidf.estimate_utm_crs())

    bounds_m = roidf.total_bounds
    with_m   = max(1.0, bounds_m[2] - bounds_m[0])
    height_m = max(1.0, bounds_m[3] - bounds_m[1])

    px_x_total = max(1, int(with_m / res))
    px_y_total = max(1, int(height_m / res))

    # 2) memory budget per chunk, in bytes
    budget = min(target_mb, ram_gb * 1024 / 8) * 1024 ** 2

    # 3) spatial size: multiple of 256 so that all bands of one scene fit
    side = int((budget / (nbands * bytes_per_px)) ** 0.5)
    side = max(256, (side // 256) * 256)

    cy = min(side, px_y_total)
    cx = min(side, px_x_total)

    # 4) time: group as many scenes as still fit the budget
    per_scene = nbands * cy * cx * bytes_per_px
    ct = int(max(1, min(nscenes, budget // per_scene)))

    return ct, nbands, cy, cx
