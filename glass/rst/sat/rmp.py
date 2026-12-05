"""
Resampling methods for Satellite images
"""

from __future__ import annotations

import os
from joblib import Parallel, delayed

from glass.cons.sat  import get_lwibands
from glass.dtt.stl   import unzip_img
from glass.pys.oss   import fprop, mkdir, lst_ff, cpu_cores
from glass.prop.df   import is_shp
from glass.pys.tm    import now_as_str
from glass.prop.ext  import get_ext
from glass.prop.prj  import get_epsg
from glass.dtt.toshp import coords_to_boundshp
from glass.wenv.grs  import grass_session
from glass.rst.alg   import grsrstcalc
from glass.it.rst        import rst_to_grs, grs_to_rst, grs_to_mask
from glass.it.shp        import shp_to_grs
from glass.wenv.grs      import shp_to_region, align_region, rst_to_region
from glass.rst.rcls.grs  import set_null
from glass.dtt.rst.torst import grsshp_to_grsrst as shp_to_rst

from glass.cons.sat  import get_lwibands
from glass.dtt.stl   import unzip_img
from glass.pys.oss   import fprop, mkdir
from glass.prop.df   import is_shp
from glass.pys.tm    import now_as_str
from glass.prop.ext  import get_ext
from glass.prop.prj  import get_epsg
from glass.dtt.toshp import coords_to_boundshp
from glass.wenv.grs  import grass_session
from glass.rst.alg   import grsrstcalc
from glass.it.rst        import rst_to_grs, grs_to_rst, grs_to_mask
from glass.it.shp        import shp_to_grs
from glass.wenv.grs      import shp_to_region, align_region, rst_to_region
from glass.rst.rcls.grs  import set_null
from glass.dtt.rst.torst import grsshp_to_grsrst as shp_to_rst


def resample_s2img(imgzip: str, ref: str, ofolder: str, reflyr: str | None = None, bands: list[str] | None = None,
                   norm: bool | None = None, refband: str | None = None, mask: str | None = None) -> list[str]:
    """
    Unzip a Sentinel-2 product and resample its bands to a common 10 m grid
    clipped to a reference extent (GRASS GIS).

    Parameters
    ----------
    imgzip : str
        Sentinel-2 ``.zip``.
    ref : str
        Vector or raster with the extent.
    ofolder : str
        Output folder.
    reflyr : str, optional
        Layer of ``ref``.
    bands : list of str, optional
        Bands (default land-use bands).
    norm : bool, optional
        Normalise reflectances.
    refband : str, optional
        Band whose grid is used.
    mask : str, optional
        Vector/raster mask.

    Returns
    -------
    list of str
        Output rasters.

    Raises
    ------
    ValueError
        If no reference band is found.
    """

    bandsww = bands if bands else get_lwibands()

    refband = refband if refband and refband in bandsww else \
        bandsww[0]

    # Check if outfolder exists
    if not os.path.exists(ofolder):
        mkdir(ofolder, overwrite=None)
    
    # Create Workspace
    ws = mkdir(os.path.join(ofolder, now_as_str(utc=True)))

    # Unzip Image
    _bands = unzip_img(imgzip, ws, bands=bandsww)

    # ref raster
    refrst = _bands[refband]
    img_epsg = get_epsg(refrst)
    
    # Get reference Shapefile
    if not is_shp(ref):
        left, right, bottom, top = get_ext(ref, oepsg=img_epsg, geolyr=reflyr)

        refshp = coords_to_boundshp(
            (left, top),
            (right, bottom), img_epsg,
            os.path.join(ws, 'refshp.shp')
        )
    
    else:
        refshp = ref

    # Get image date
    iname = fprop(imgzip, 'fn')
    idate = iname.split('_')[2]
    idate = idate.split('T')[0]

    # Start GRASS GIS Session
    grsb = grass_session(ws, loc='resample', srs=refrst)

    # Import all bands we want
    gbands = [rst_to_grs(
        _bands[b], f'{b}_{idate}'
    ) for b in _bands]

    # Import Clip shape to GRASS GIS
    clip_shp = shp_to_grs(refshp, asCMD=True)

    # Set Clip Shape as region
    shp_to_region(clip_shp)

    # Align region
    align_raster = None
    for band in gbands:
        if refband in band:
            align_raster = band
            break
    
    if not align_raster:
        raise ValueError('No Align Raster')
    
    align_region(align_raster)

    # Clip Shape to Raster
    clip_rst = shp_to_rst(
        clip_shp, 1, f'rst_{clip_shp}',
        cmd=True
    )

    # Set Mask
    rst_to_region(clip_rst)
    grs_to_mask(clip_rst)

    # Export bands
    # Set 0 as NULL
    # Put 0 as NoData Value

    reverse_mask = None
    if mask:
        if is_shp(mask):
            gmask = shp_to_grs(mask)

            # Convert to raster
            rmask = shp_to_rst(
                gmask, 1, f'rst_{gmask}',
                cmd=True
            )
    
        else:
            rmask = rst_to_grs(mask)

        reverse_mask = grsrstcalc(
            f"if(isnull({rmask}), 1, null())",
            f"reverse_{rmask}",
            ascmd=True
        )
    
    bands_lst = []

    for i in gbands:
        if i == 'SCL':
            ob = grs_to_rst(
                iband, os.path.join(ofolder, f'{i}.tif'),
                dtype="Int32", nodata=0
            )

            bands_lst.append(ob)
            continue

        set_null(i, 0, ascmd=True)

        if norm:
            exp = f"{i} / 10000.0" if not reverse_mask else \
                f"({i} / 10000.0) * {reverse_mask}"
            
            iband = grsrstcalc(exp, f'norm_{i}')

            _dtype = "Float64"
        
        else:
            iband = i if not reverse_mask else \
                grsrstcalc(f"{i} * {reverse_mask}", f'masked_{i}')
            
            _dtype = "Int32"
        
        ob = grs_to_rst(
            iband, os.path.join(ofolder, f'{i}.tif'),
            dtype=_dtype, nodata=0
        )

        bands_lst.append(ob)

    return bands_lst


def resample_s2img_shp(shp: str, folder: str, ofolder: str, refgeo: str | None = None) -> str:
    """
    Unzip and resample the Sentinel-2 products listed in a footprints file, one
    output folder per month.

    Parameters
    ----------
    shp : str
        Footprints file (``title`` and ``beginposit`` columns).
    folder : str
        Folder with the ``.zip`` products.
    ofolder : str
        Output folder.
    refgeo : str, optional
        Raster/vector used as reference and clip.

    Returns
    -------
    str
        ``ofolder``.
    """

    import pandas as pd

    from glass.rd.shp  import shp_to_obj
    from glass.pys.tm  import now_as_str
    from glass.pys.oss import lst_ff, mkdir, del_folder
    from glass.dtt.stl import unzip_img
    from glass.rst.rmp import match_cellsize_and_clip

    # List images in folder
    imgs = lst_ff(folder, file_format='.zip')

    # Read shapefile with the images list
    img_df = shp_to_obj(shp)

    # Get months
    img_df['date']  = pd.to_datetime(img_df.beginposit)#, format='%Y%m%d%H%M%S')
    img_df['date']  = img_df.date.dt.floor('s')
    img_df['month'] = img_df.date.dt.month

    months = img_df.month.unique()
    months.sort()

    # Resample
    for m in months:
        imgs = img_df[img_df.month == m]
    
        if not imgs.shape[0]: continue
    
        mf = mkdir(os.path.join(ofolder, f"m_{str(m)}"))
    
        for i, r in imgs.iterrows():
            zfolder = mkdir(os.path.join(mf, now_as_str()), overwrite=True)
            _zip = os.path.join(folder, f"{r.title}.zip")
        
            if os.path.exists(_zip):
                # Unzip images
                bands = unzip_img(_zip, zfolder)
    
                # Match cellsize and clip
                bands = match_cellsize_and_clip(
                    [bands[b] for b in bands],
                    bands["B02_10m"], mf,
                    isint=True, clipgeo=refgeo,
                    ws=zfolder
                )
            
                # Remove temporary data
                del_folder(zfolder)

    return ofolder


def rsp_s2img_parallel(imgs: str, clipshp: str, band: list[str], out: str, maskfile: str | None = None) -> str:
    """
    Run :func:`resample_s2img` for every ``.zip`` of a folder in parallel.

    Parameters
    ----------
    imgs : str
        Folder with the products.
    clipshp : str
        Extent file.
    band : list of str
        Bands.
    out : str
        Output folder.
    maskfile : str, optional
        Mask.

    Returns
    -------
    str
        ``out``.
    """

    imgfiles = lst_ff(imgs, file_format='.zip')

    if not os.path.exists(out):
        mkdir(out)
    
    tasks, idates = [], []
    for img in imgfiles:
        iname = fprop(img, 'fn')
        _idate = iname.split('_')[2]
        idate = _idate.split('T')[0]

        if idate in idates:
            idate = f'{idate}_{_idate.split('T')[1]}'

        r_out = os.path.join(
            out, f'img_{idate}'
        )
        tasks.append((
            img, clipshp, r_out,
            None, band, True, 'B02', maskfile
        ))

        idates.append(idate)
    
    cpus = cpu_cores() - 10

    Parallel(n_jobs=cpus)(
        delayed(resample_s2img)(*task)
        for task in tasks
    )

    return out

