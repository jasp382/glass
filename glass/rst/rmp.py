"""
Resample Raster Files
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from osgeo import gdal



def match_cellsize_and_clip(rstBands: list[str], refRaster: str, outFolder: str, clipgeo: str | None = None,
                            isint: bool | None = None, ws: str | None = None) -> list[str]:
    """
    Resample bands to the grid of a reference raster and optionally clip them
    (GRASS GIS), e.g. Sentinel-2 20/60 m bands to 10 m.

    Parameters
    ----------
    rstBands : list of str
        Input rasters.
    refRaster : str
        Reference raster.
    outFolder : str
        Output folder.
    clipgeo : str, optional
        Raster or vector used as mask.
    isint : bool, optional
        Write integer outputs.
    ws : str, optional
        Working folder.

    Returns
    -------
    list of str
        Output rasters.
    """
    
    import os
    from glass.prop.df  import is_rst
    from glass.prop.prj import rst_epsg
    from glass.wenv.grs import grass_session
    from glass.pys.oss  import fprop, mkdir
    from glass.pys.tm   import now_as_str
    
    # Check if outfolder exists
    if not os.path.exists(outFolder):
        mkdir(outFolder, overwrite=None)
    
    # Get EPSG from refRaster
    epsg = rst_epsg(refRaster, returnIsProj=None)
    
    """
    Start GRASS GIS Session
    """
    ws = mkdir(os.path.join(outFolder, now_as_str())) \
        if not ws else ws
    grsb = grass_session(ws, loc='resample', srs=epsg)
    
    """
    Import packages related with GRASS GIS
    """
    from glass.it.rst        import rst_to_grs, grs_to_rst, grs_to_mask
    from glass.wenv.grs      import rst_to_region
    from glass.it.shp        import shp_to_grs
    from glass.dtt.rst.torst import grsshp_to_grsrst as shp_to_rst
    
    # Send Ref Raster to GRASS GIS and set region
    extRst = rst_to_grs(refRaster, 'ext_rst')
    rst_to_region(extRst)
    
    # Import all bands in rstBands
    grs_bands = [rst_to_grs(i, fprop(i, 'fn')) for i in rstBands]
    
    if clipgeo:
        clip_is_rst = is_rst(clipgeo)

        # Add clipgeo to GRASS
        if not clip_is_rst:
            if '.gdb' in clipgeo:
                lyr = os.path.basename(clipgeo)

                clipgeo = os.path.dirname(clipgeo)

                if clipgeo[-4:] != '.gdb':
                    clipgeo = os.path.dirname(clipgeo)
            
            else:
                lyr = None
            
            grs_clip = shp_to_grs(clipgeo, asCMD=True, lyrname=lyr)

            # SHP to Raster
            rst_clip = shp_to_rst(
                grs_clip, 1, f'rst_{grs_clip}',
                cmd=True
            )
        
        else:
            rst_clip = rst_to_grs(clipgeo, fprop(clipgeo, 'fn'))

        # Set region using
        rst_to_region(rst_clip)

        # Set mask
        grs_to_mask(rst_clip)
    
    # Export bands
    return [grs_to_rst(
        i, os.path.join(outFolder, i + '.tif'),
        dtype="Int32" if isint else "Float32"
    ) for i in grs_bands]


def resample_by_majority(refrst: str | gdal.Dataset, valrst: str | gdal.Dataset, out_rst: str) -> str:
    """
    Resample a fine integer raster to a coarser reference grid using the
    majority value in each reference cell.

    Parameters
    ----------
    refrst : str or osgeo.gdal.Dataset
        Reference raster.
    valrst : str or osgeo.gdal.Dataset
        Raster with the values (integer).
    out_rst : str
        Output raster.

    Returns
    -------
    str
        ``out_rst``.
    """

    import numpy        as np
    from osgeo          import gdal
    from glass.prop.img import get_cell_size, get_nd, rst_epsg
    from glass.wt.rst   import obj_to_rst

    # Data to Array
    if type(refrst) == gdal.Dataset:
        refsrc = refrst
    
    else:
        refsrc = gdal.Open(refrst)
    
    if type(valrst) == gdal.Dataset:
        valsrc = valrst
    else:
        valsrc = gdal.Open(valrst)

    refnum = refsrc.ReadAsArray()
    valnum = valsrc.ReadAsArray()

    # Get Ref shape
    ref_shape = refnum.shape

    # in a row, how many cells valnum are for each refnum cell
    refcs = int(get_cell_size(refsrc)[0])
    valcs = int(get_cell_size(valsrc)[0])
    dcell = int(refcs / valcs)

    # Valnum must be of int type

    # Create generalized/resampled raster
    resnum = np.zeros(ref_shape, dtype=valnum.dtype)

    for row in range(ref_shape[0]):
        for col in range(ref_shape[1]):
            resnum[row, col] = np.bincount(
                valnum[row*dcell:row*dcell+dcell, col*dcell : col*dcell+dcell].reshape(dcell*dcell)
            ).argmax()
    
    # Export out raster
    return obj_to_rst(
        resnum, out_rst,
        refsrc.GetGeoTransform(), rst_epsg(refsrc),
        noData=get_nd(valsrc)
    )

