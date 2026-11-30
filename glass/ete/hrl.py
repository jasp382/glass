"""
Tools to help validate high resolution layers
"""

from __future__ import annotations

import os
import pandas as pd


def osm_vs_imd(osmshp: str, imdrst: str, outshp: str, outrst: str | None = None) -> str:
    """
    Compare OSM polygons with the Copernicus Imperviousness Density layer: area
    of OSM in each 10 m cell.

    Parameters
    ----------
    osmshp : str
        OSM polygons.
    imdrst : str
        Imperviousness raster.
    outshp : str
        Output fishnet file.
    outrst : str, optional
        Output raster.

    Returns
    -------
    str
        ``outshp``.
    """

    from glass.pys.oss  import mkdir, fprop
    from glass.wenv.grs import grass_session
    from glass.smp.fish import nfishnet_fm_rst
    from glass.rd.shp   import shp_to_obj
    from glass.wt.shp   import df_to_shp
    from glass.dtt.mge  import shps_to_shp

    obname = fprop(outshp, 'fn')

    ws  = mkdir(os.path.join(
        os.path.dirname(outshp), f"tmp{obname}"
    ), overwrite=True)

    # Create fishnet based on imdrst
    fishfolder = mkdir(os.path.join(ws, 'fishnet'))
    fishnets   = nfishnet_fm_rst(imdrst, 500, 500, fishfolder)

    # Start GRASS GIS Session
    loc = f"loc_{obname}"

    gb = grass_session(ws, loc=loc, srs=imdrst)

    # GRASS GIS Modules
    from glass.it.shp        import shp_to_grs, grs_to_shp
    from glass.it.rst        import rst_to_grs, grs_to_rst
    from glass.gp.gen        import dissolve
    from glass.tbl.col import add_fields
    from glass.tbl.grs import cols_calc
    from glass.gp.ovl.grs    import grsintersection
    from glass.smp.pnt       import sample_to_points
    from glass.dtt.rst.torst import grsshp_to_grsrst

    # Import data
    osmgrs = shp_to_grs(osmshp, fprop(osmshp, 'fn'), filterByReg=True)
    imdgrs = rst_to_grs(imdrst, fprop(imdrst, 'fn'))

    # Dissolve
    add_fields(osmgrs, {'gencol': 'integer'}, api="grass")
    cols_calc(osmgrs, "gencol", 1, "gencol IS NULL", ascmd=None)

    osmdiss = dissolve(osmgrs, 'osmdissolve', "gencol", api='grass')

    # For each fishnet
    fishres = []
    for fshp in fishnets:
        fnetgrs = shp_to_grs(fshp, fprop(fshp, 'fn'))

        # Intersect fishnet with osm polygons
        iosmfish = grsintersection(fnetgrs, osmdiss, f'i_{fnetgrs}')

        # Export intersection result to file
        ishp = grs_to_shp(iosmfish, os.path.join(
            ws, f"{iosmfish}.shp"
        ), 'area')

        # Export fishnet centroids
        fishpnt = grs_to_shp(fnetgrs, os.path.join(
            ws, f'pnt_{fnetgrs}.shp'
        ), 'centroid')

        # Import centroids
        pntgrs = shp_to_grs(fishpnt, fprop(fishpnt, 'fn'))

        # Extract IMD values to points
        add_fields(pntgrs, {'imdval' : "double precision"}, api="grass")
        sample_to_points(pntgrs, 'imdval', imdgrs)

        # Export points with raster values
        pntval = grs_to_shp(pntgrs, os.path.join(
            ws, f'{pntgrs}_val.shp'
        ), 'point')

        # Read data as Dataframes
        idf    = shp_to_obj(ishp)
        fishdf = shp_to_obj(fshp)
        pdf    = shp_to_obj(pntval)

        idf = idf[~idf.a_cat.isna()]
        idf['a_cat'] = idf.a_cat.astype(int)

        # Get field with area
        idf["garea"] = idf.geometry.area

        # Get area with OSM data in each cell
        areabycell = pd.DataFrame({
            'iarea' : idf.groupby(['a_cat'])['garea'].agg('sum')
        }).reset_index()

        # Join with original fishnet
        fishdf['cellid'] = fishdf.index + 1

        fishdf = fishdf.merge(
            areabycell, how='left', left_on='cellid', right_on='a_cat'
        )

        fishdf['iarea'] = fishdf.iarea.fillna(value=0)

        fishdf["urbanp"] = fishdf.iarea * 100 / fishdf.geometry.area

        # Get IMD Values
        dpcols = [c for c in pdf.columns.values if c != 'imdval']
        pdf.drop(dpcols, axis=1, inplace=True)
        pdf['pid'] = pdf.index + 1

        fishdf = fishdf.merge(pdf, how='left', left_on="cellid", right_on="pid")
        fishdf.drop(["a_cat", "pid"], axis=1, inplace=True)

        # Save result
        fshwd = df_to_shp(fishdf, os.path.join(ws, f'vsimd_{fnetgrs}.shp'))

        fishres.append(fshwd)
    
    # Merge Shapefiles
    shps_to_shp(fshwd, outshp, api="pandas")

    # Shapefile to Raster
    if outrst:
        outgrs = shp_to_grs(outshp, fprop(outshp, 'fn'))

        rstgrs = grsshp_to_grsrst(outgrs, 'urbanp', fprop(outrst, 'fn'))

        grs_to_rst(rstgrs, outrst, as_cmd=True, rtype=float)

    return outshp





def osmvsimd_multiproc(imdfolder: str, osmfolder: str, ofolder: str) -> str:
    """
    Run :func:`osm_vs_imd` in parallel for files of two folders paired by id.

    Parameters
    ----------
    imdfolder : str
        Folder with imperviousness rasters.
    osmfolder : str
        Folder with OSM files.
    ofolder : str
        Output folder.

    Returns
    -------
    str
        ``ofolder``.
    """


    import datetime as dt

    from glass.pys.oss  import lst_ff

    now    = dt.datetime.utcnow().replace(microsecond=0)
    nowstr = now.strftime('%Y%m%d%H%M%S')

    logf = os.path.join(ofolder, f"log_{nowstr}.json")

    imddf = pd.DataFrame([{
        'imdid' : int(f.split('.')[0].split('_')[-1]),
        'imd'   : f
    } for f in lst_ff(
        imdfolder, rfilename=True, file_format='.shp'
    )])

    osmdf = pd.DataFrame([{
        'osmid'  : int(f.split('.')[0].split('_')[-1]),
        'osmshp' : f
    } for f in lst_ff(
        osmfolder, rfilename=True, file_format='.shp'
    )])

    imdf = imddf.merge(osmdf, how="outer", left_on="imdid", right_on="osmid")

    imdf = imdf[~imdf.imd.isna()]
    imdf = imdf[~imdf.osmshp.isna()]

    return ofolder

