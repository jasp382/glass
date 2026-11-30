"""
Merge, combine and mosaic
"""

from __future__ import annotations

import os

from glass.wenv.grs import grass_session
from glass.pys.tm   import now_as_str
from glass.pys.oss  import lst_ff, fprop
from glass.prop.df   import is_shp
from glass.prop.prj import get_epsg
from glass.prop.ext  import get_ext
from glass.wenv.grs      import shp_to_region, align_region, rst_to_region
from glass.dtt.toshp import coords_to_boundshp
from glass.it.rst import rst_to_grs, grs_to_rst, grs_to_mask
from glass.it.shp import shp_to_grs
from glass.rst.mos.grs import rseries
from glass.dtt.rst.torst import grsshp_to_grsrst as shp_to_rst



def fullgrass_rseries(inrst: str | list[str], refrst: str, method: str | list[str], orst: str | list[str],
                      rst_type: str | None = None, nd: int | float | None = None,
                      loc_bname: str | None = None) -> str | list[str]:
    """
    Per-cell statistics over a set of rasters (``r.series``), handling the GRASS
    session.

    Parameters
    ----------
    inrst : str or list of str
        Rasters or a folder with GeoTIFFs.
    refrst : str
        Raster defining the location.
    method : str or list of str
        ``r.series`` method(s), e.g. ``'average'``, ``'maximum'``.
    orst : str or list of str
        Output raster(s), one per method.
    rst_type : str, optional
        Output GDAL type.
    nd : int or float, optional
        Output NoData.
    loc_bname : str, optional
        Prefix of the location name.

    Returns
    -------
    str or list of str
        Output raster(s).

    Raises
    ------
    ValueError
        If ``method`` and ``orst`` lists have different lengths.
    """

    loc = now_as_str() if not loc_bname else f'{loc_bname}_{now_as_str()}'

    if type(inrst) == str and os.path.isdir(inrst):
        ws = inrst

        rfiles = lst_ff(inrst, file_format='.tif')
    
    else:
        rfiles = inrst
        ws = os.path.dirname(rfiles[0])

    gbase = grass_session(ws, loc=loc, srs=refrst)

    rsts = [rst_to_grs(r) for r in rfiles]

    if type(method) == list and type(orst) == list:
        if len(method) != len(orst):
            raise ValueError('When applied several methods, orst should be a list')
        
        res = []
        for i, meth in enumerate(method):
            rs = rseries(rsts, fprop(orst[i], 'fn'), meth, as_cmd=True)

            _orst = grs_to_rst(rs, orst[i], dtype=rst_type, nodata=nd)
            res.append(_orst)
        
        return res

    prst = rseries(rsts, fprop(orst, 'fn'), method, as_cmd=True)

    grs_to_rst(prst, orst, dtype=rst_type, nodata=nd)

    return orst


def fullgrass_rpatch(rsts: list[str], refrst: str, out: str, nthreads: int = 1, ndVal: int | float | None = None,
                     dType: str | None = None, loc_bname: str | None = None, mask: str | None = None) -> str:
    """
    Mosaic rasters (``r.patch``), handling the GRASS session, optionally masked
    by a file extent.

    Parameters
    ----------
    rsts : list of str
        Rasters (earlier ones win where they overlap).
    refrst : str
        Raster defining the location and alignment.
    out : str
        Output raster.
    nthreads : int, default 1
        Number of threads.
    ndVal : int or float, optional
        Output NoData.
    dType : str, optional
        Output GDAL type.
    loc_bname : str, optional
        Prefix of the location name.
    mask : str, optional
        Vector or raster whose extent limits the output.

    Returns
    -------
    str
        ``out``.
    """

    loc = now_as_str() if not loc_bname else f'{loc_bname}_{now_as_str()}'
    ws = os.path.dirname(out)
    gbase = grass_session(ws, loc=loc, srs=refrst)

    from glass.rst.mos.grs import rsts_to_mosaic

    grsts = [rst_to_grs(r) for r in rsts]

    gout = rsts_to_mosaic(grsts, fprop(out, 'fn'), _nprocs=nthreads)

    if mask:
        epsg = get_epsg(refrst)
        # Check if mask is a shape
        # If not, convert to vector

        if not is_shp(mask):
            left, right, bottom, top = get_ext(mask, oepsg=epsg)

            maskshp = coords_to_boundshp(
                (left, top),
                (right, bottom), epsg,
                os.path.join(ws, loc, 'maskshape.shp')
            )
        
        else:
            maskshp = mask

        # Import Mask
        clip_shp = shp_to_grs(maskshp, asCMD=True)

        # Change region
        shp_to_region(clip_shp)

        # Align region with reference raster
        gref = rst_to_grs(refrst)
        align_region(gref)

        maskrst = shp_to_rst(
            clip_shp, 1, f'rst_{clip_shp}',
            cmd=True
        )

        rst_to_region(maskrst)
        grs_to_mask(maskrst)

    grs_to_rst(
        gout, out, as_cmd=True,
        dtype=dType, nodata=ndVal
    )

    return out


def bnds_to_mosaic(bands: dict[str, list[str]], outdata: str, ref_raster: str, loc: str | None = None) -> dict[str, str]:
    """
    Mosaic the tiles of each band of a satellite image (maximum value where they
    overlap).

    Parameters
    ----------
    bands : dict of {str: list of str}
        Band name -> tile rasters.
    outdata : str
        Output folder.
    ref_raster : str
        Raster defining the location and region.
    loc : str, optional
        Location name.

    Returns
    -------
    dict of {str: str}
        Band name -> output raster.
    """
    
    """
    Start GRASS GIS Session
    """
    
    from glass.prop.prj import rst_epsg

    # Get EPSG from refRaster
    epsg = rst_epsg(ref_raster, returnIsProj=None)
    
    LOC = loc if loc else 'gr_loc'
    grass_base = grass_session(outdata, loc=LOC, srs=epsg)
    
    # ************************************************************************ #
    # GRASS MODULES #
    # ************************************************************************ #
    from glass.it.rst import rst_to_grs, grs_to_rst
    from glass.wenv.grs import rst_to_region
    # ************************************************************************ #
    # SET GRASS GIS LOCATION EXTENT #
    # ************************************************************************ #
    extRst = rst_to_grs(ref_raster, 'extent_raster')
    rst_to_region(extRst)
    # ************************************************************************ #
    # SEND DATA TO GRASS GIS #
    # ************************************************************************ #
    grs_bnds = {}
    
    for bnd in bands:
        l= []
        for b in bands[bnd]:
            bb = rst_to_grs(b, fprop(b, 'fn'))
            l.append(bb)
        
        grs_bnds[bnd] = l
    # ************************************************************************ #
    # PATCH bands and export #
    # ************************************************************************ #
    for bnd in grs_bnds:
        mosaic_band = rseries(grs_bnds[bnd], bnd, 'maximum')
        
        grs_bnds[bnd] = grs_to_rst(mosaic_band, os.path.join(
            outdata, mosaic_band + '.tif'
        ), as_cmd=True)
    
    return grs_bnds

