"""
Clipping tools
"""

from __future__ import annotations

import os

from glass.pys.oss import fprop


def grsclip(inshp: str, clipshp: str | None, outshp: str, cmd: bool | None = None, clip_by_region: bool | None = None) -> str:
    """
    Clip a GRASS GIS vector (``v.clip``).

    Parameters
    ----------
    inshp : str
        Input GRASS vector.
    clipshp : str or None
        Clip GRASS vector (ignored with ``clip_by_region``).
    outshp : str
        Output GRASS vector.
    cmd : bool, optional
        Run as a shell command.
    clip_by_region : bool, optional
        Clip by the current region (``-r``).

    Returns
    -------
    str
        ``outshp``.
    """

    if not cmd:
        from grass.pygrass.modules import Module
        
        if not clip_by_region:
            vclip = Module(
                "v.clip", input=inshp, clip=clipshp,
                output=outshp, overwrite=True, run_=False, quiet=True
            )
        else:
            vclip = Module(
                "v.clip", input=inshp, output=outshp, overwrite=True,
                flags='r', run_=False, quiet=True
            )
        
        vclip()
    
    else:
        from glass.pys import execmd

        clipstr = f" clip={clipshp}" if clipshp else ""
        flag = "-r " if not clipshp else ""
        
        rcmd = execmd((
            f"v.clip input={inshp}{clipstr} "
            f"output={outshp} {flag}--overwrite --quiet"
        ))
    
    return outshp


def clip(inFeat: str, clipFeat: str, outFeat: str, api_gis: str = "grass", clip_by_region: bool | None = None) -> str:
    """
    Clip a layer by another.

    Parameters
    ----------
    inFeat : str
        Input (file or GRASS vector).
    clipFeat : str
        Clip layer.
    outFeat : str
        Output.
    api_gis : str, default "grass"
        ``'grass'``, ``'pygrass'`` or ``'ogr2ogr'``.
    clip_by_region : bool, optional
        Clip by the GRASS region.

    Returns
    -------
    str
        ``outFeat``.

    Raises
    ------
    ValueError
        If ``api_gis`` is unknown.
    """
    
    if api_gis == "pygrass" or api_gis == "grass":
        from glass.wenv.grs import grass_session
        from glass.prop.prj import get_epsg

        epsg = get_epsg(inFeat)

        work = os.path.dirname(outFeat)
        refname = fprop(outFeat, 'fn')
        loc = f"loc_{refname}"

        grsbase = grass_session(work, loc=loc, srs=epsg)

        from glass.it.shp import shp_to_grs, grs_to_shp

        shp = shp_to_grs(  inFeat, fprop(inFeat, 'fn'))
        clp = shp_to_grs(clipFeat, fprop(clipFeat, 'fn'))

        # Clip
        rslt = grsclip(
            shp, clp, refname,
            cmd=True if api_gis == "grass" else None,
            clip_by_region=clip_by_region
        )

        # Export
        grs_to_shp(rslt, outFeat, 'area')
    
    elif api_gis == 'ogr2ogr':
        from glass.pys     import execmd
        from glass.prop.df import drv_name

        rcmd = execmd((
            f"ogr2ogr -f \"{drv_name(outFeat)}\" {outFeat} {inFeat} "
            f"-clipsrc {clipFeat} -clipsrclayer {fprop(clipFeat, 'fn')}"
        ))
    
    else:
        raise ValueError(f"{api_gis} is not available!")
    
    return outFeat


def clip_shp_by_listshp(inShp: str, clipLst: list[str], outLst: list[str]) -> list[str]:
    """
    Clip a GRASS GIS vector by each vector of a list.

    Parameters
    ----------
    inShp : str
        Input GRASS vector.
    clipLst : list of str
        Clip GRASS vectors.
    outLst : list of str
        Output names (same order).

    Returns
    -------
    list of str
        ``outLst``.
    """
    
    o = [grsclip(
        inShp, clipLst[i], outLst[i], cmd=True
    ) for i in range(len(clipLst))]
    
    return outLst


def clipshp_shpinfolder(ishp: str, clipshps: str, ofolder: str, bname: str | None = None) -> str:
    """
    Clip a file by each file of a folder (GRASS GIS, in parallel).

    Parameters
    ----------
    ishp : str
        Input file.
    clipshps : str
        Folder with the clip files.
    ofolder : str
        Output folder.
    bname : str, optional
        Prefix of the outputs.

    Returns
    -------
    str
        ``ofolder``.
    """

    import pandas as pd

    from glass.pys.oss  import lst_ff
    from glass.prop.prj import get_epsg
    from glass.wenv.grs import grass_session

    ishpname = fprop(ishp, 'fn')
    bname = ishpname if not bname else bname

    # List clip shapes and get their id's

    # assuming file id is the last part of the filename
    # {filename}_{id}.shp
    # id must be an integer

    cshps = pd.DataFrame([{
        'fid' : int(f.split('.')[0].split('_')[-1]),
        'shp' : f
    } for f in lst_ff(
        clipshps, rfilename=True, file_format='.shp'
    )])

    # Start GRASS GIS Session
    loc = f'loc_{os.path.basename(ofolder).replace("_", "")}'
    gb = grass_session(ofolder, loc=loc, srs=get_epsg(ishp))

    from glass.it.shp   import shp_to_grs, grs_to_shp
    from glass.wenv.grs import shp_to_region

    # Import in_shp
    ingrsv = shp_to_grs(ishp, ishpname)

    # Set region
    shp_to_region(ingrsv, 10)

    # Run clip
    for i, row in cshps.iterrows():
        # Import clip features
        cfeat = shp_to_grs(
            os.path.join(clipshps, row.shp),
            fprop(row.shp, 'fn'))
    
        # Clip
        clipfeat = grsclip(ingrsv, cfeat, f'{bname}_{str(row.fid)}', cmd=True)
    
        # Export
        grs_to_shp(clipfeat, os.path.join(
            ofolder, f'{clipfeat}.shp'
        ), 'area')

    return ofolder

