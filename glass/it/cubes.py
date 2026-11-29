"""
Stack GeoTIFF files into a Zarr data cube.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import xarray as xr


def check_compatibility(datasets: list[xr.DataArray], crs_list: list) -> None:
    """
    Check that all datasets have the same shape and SRS.

    Parameters
    ----------
    datasets : list of xarray.DataArray
        Rasters opened with ``rioxarray``.
    crs_list : list
        SRS (e.g. EPSG code) of each dataset.

    Raises
    ------
    ValueError
        If shapes or SRS differ.
    """
    shapes   = [ds.rio.shape for ds in datasets]
    if len(set(shapes)) > 1:
        raise ValueError(f"Shapes diferentes entre os GeoTIFFs: {shapes}")
    if len(set(crs_list)) > 1:
        raise ValueError(f"Sistemas de coordenadas diferentes: {crs_list}")


def gtifs_to_cube(geotifs: str | list[str], ocube: str, chunksize: tuple[int, int] = (512, 512),
                  featname: list[str] | None = None) -> str:
    """
    Stack single-band GeoTIFFs along a ``feature`` dimension and save them as
    a compressed Zarr store.

    Parameters
    ----------
    geotifs : str or list of str
        GeoTIFF files (or a folder with them). All must have the same shape and
        SRS.
    ocube : str
        Output Zarr store.
    chunksize : tuple of (int, int), default (512, 512)
        Chunk size in ``(x, y)``.
    featname : list of str, optional
        Names of the features, one per file; file names are used otherwise.

    Returns
    -------
    str
        ``ocube``.
    """

    import os
    import xarray as xr
    import numcodecs

    from glass.pys.oss import lst_ff, fprop
    from glass.rd.rst import rst_to_dset
    from glass.prop.prj import get_epsg

    if isinstance(geotifs, str) and os.path.isdir(geotifs):
        geotifs = lst_ff(geotifs, file_format='.tif')

    # Carregar GeoTIFFs com chunks para tirar proveito da RAM disponível
    datasets = rst_to_dset(geotifs, chunks=chunksize, api='rio')

    check_compatibility(datasets, [get_epsg(r) for r in geotifs])

    # Empilhar as features na dimensão 'feature'
    data_cube = xr.concat(datasets, dim='feature')

    # Nomear a dimensão 'feature' conforme os ficheiros
    featname = featname if isinstance(featname, list) and \
        len(featname) == len(geotifs) else None
    
    if not featname: 
        fnames = [fprop(rst, 'fn') for rst in geotifs]
    
    else:
        fnames = featname
    
    data_cube = data_cube.assign_coords(feature=fnames)

    # Save to file
    if not data_cube.name:
        data_cube.name = 'cubefeats'

    compressor = numcodecs.Zlib(level=5)
    data_cube.to_zarr(ocube, encoding={
        data_cube.name: {'compressor': compressor, 'chunks': (1, chunksize[0], chunksize[1])}   
    })

    return ocube

