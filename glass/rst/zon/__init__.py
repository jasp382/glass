"""
Grouping and Zonal geometries
"""

from __future__ import annotations

import os


def zonal_geometry(in_rst: str, out_rst: str, work: str) -> str:
    """
    Replace each raster object (clump) by its area, like ArcGIS Zonal Geometry
    (``r.object.geometry`` + ``r.reclass``).

    Parameters
    ----------
    in_rst : str
        GRASS raster with objects.
    out_rst : str
        Output GRASS raster.
    work : str
        Folder for the report and rules files.

    Returns
    -------
    str
        ``out_rst``.
    """
    
    import codecs
    from grass.pygrass.modules import Module
    from glass.rst.rcls.grs import grs_rcls
    
    txt_file = os.path.join(work, 'report.txt')
    r_geometry = Module(
        'r.object.geometry', input=in_rst, output=txt_file, flags='m',
        separator=',', overwrite=True, quiet=True, run_=False
    )
    r_geometry()
    
    recls_rules = os.path.join(work, 'reclass.txt')
    opened_rules = open(txt_file, 'r')
    with codecs.open(recls_rules, 'w', encoding='utf-8') as f:
        c = 0
        for line in opened_rules.readlines():
            if not c:
                c+=1
            else:
                cols = line.split(',')
                f.write(f'{cols[0]}  = {str(int(float(cols[1])))} \n')
        f.close()
        opened_rules.close()
    
    grs_rcls(in_rst, recls_rules, out_rst, as_cmd=True)
    
    return out_rst


def rst_stats_eachfeat(vec: str, rst: str, col: str, meth: str, outvec: str) -> str:
    """
    Raster statistic for each polygon written to a column (``v.rast.stats``),
    handling the GRASS session.

    Parameters
    ----------
    vec : str
        Polygon file.
    rst : str
        Raster.
    col : str
        Output column.
    meth : str
        Statistic (e.g. ``'average'``).
    outvec : str
        Output file.

    Returns
    -------
    str
        ``outvec``.
    """

    from glass.pys.oss  import fprop
    from glass.wenv.grs import grass_session
    from glass.tbl.col  import rn_cols

    # Create GRASS GIS Session
    gw = os.path.dirname(vec)
    vname = fprop(vec, 'fn')
    lc = 'l_' + vname

    gbase = grass_session(gw, loc=lc, srs=rst)

    from glass.it.shp      import shp_to_grs, grs_to_shp
    from glass.it.rst      import rst_to_grs
    from glass.rst.zon.grs import grs_rst_stats_by_feat

    # Import data
    gvec = shp_to_grs(vec, vname)
    grst = rst_to_grs(rst, fprop(rst, 'fn'))

    nvec = grs_rst_stats_by_feat(gvec, grst, col, meth, as_cmd=True)

    rn_cols(nvec, {f"{col}_{meth}" : col}, api="grass")

    # Export data
    res = grs_to_shp(nvec, outvec, 'area')

    return outvec

