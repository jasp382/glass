"""
Clouds
"""

from __future__ import annotations

import os


def rm_clouds(bands: dict[str, str], scl: str, ofolder: str) -> str:
    """
    Set the cloudy pixels of a Sentinel-2 image to NoData using its SCL layer.

    Parameters
    ----------
    bands : dict of {str: str}
        Band -> raster.
    scl : str
        Scene classification raster.
    ofolder : str
        Output folder.

    Returns
    -------
    str
        ``ofolder``.

    Notes
    -----
    Not implemented yet: the function only returns ``ofolder``.
    """


    return ofolder


def rm_anyclouds(folder: str, bands: list[str], scl: str, ff: str, ofolder: str, noclouds_raster: str) -> str:
    """
    Mask, in every image of a folder, the pixels that are cloudy in any of the
    images (Sentinel-2 SCL).

    Parameters
    ----------
    folder : str
        Folder with the bands and SCL files of several dates.
    bands : list of str
        Band identifiers in the file names.
    scl : str
        Identifier of the SCL files.
    ff : str
        Extension of the files.
    ofolder : str
        Output folder.
    noclouds_raster : str
        Output raster with the cells never cloudy.

    Returns
    -------
    str
        ``ofolder``.
    """

    from glass.pys.oss      import lst_ff, fprop
    from glass.pys.tm       import now_as_str
    from glass.wenv.grs     import grass_session
    from glass.rst.rcls.grs import rcls_rules

    # list bands
    imgs = lst_ff(folder, file_format=ff, fnpart=bands)

    # List scl
    scls = lst_ff(folder, file_format=ff, fnpart=[scl])

    # Create GRASS GIS Session
    ws, loc = ofolder, f"loc_{now_as_str()}"

    grsb = grass_session(ws, loc=loc, srs=imgs[0])

    from glass.it.rst       import rst_to_grs, grs_to_rst
    from glass.rst.rcls.grs import grs_rcls
    from glass.rst.alg      import grsrstcalc

    cldrules = rcls_rules({
        0  : 0, 1 : 0,
        2  : 'NULL', 3 : 'NULL',
        4  : 0, 5 : 0, 6 : 0, 7 : 0,
        8  : 'NULL', 9 : 'NULL',
        10 : 'NULL',
        11 : 0
    }, os.path.join(ws, loc, 'no_clouds.txt'))

    rscl = []
    for s in scls:
        # Add SCL to GRASS GIS
        _s = rst_to_grs(s, fprop(s, 'fn'))

        # Reclassify all files to get only things related to clouds
        rs = grs_rcls(_s, cldrules, f'rcls_{_s}', as_cmd=True)
        _rs = grsrstcalc(rs, f'cp_{_s}')
    
        rscl.append(_rs)

    # One file with all clouds as nodata
    cloud_rst = grsrstcalc(" + ".join(rscl), 'no_clouds')

    # Export clouds
    rcld = grs_to_rst(cloud_rst, noclouds_raster, dtype="Int32")

    return ofolder

