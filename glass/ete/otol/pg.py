"""
OpenStreetMap to Land Use/Land Cover Maps using PostGIS
"""

from __future__ import annotations

import os
import datetime as dt


def osm_to_lulc(osm: str, nomenclature: str, epsg: int, outfile: str, savedb: bool | None = None, tmpfld: str | None = None,
                overwrite_temp: bool | None = None, tmpfilesres: bool | None = None) -> tuple[str, dict]:
    """
    Convert OSM data into a land-use/land-cover map (OSM2LULC 1.5, PostGIS).

    Parameters
    ----------
    osm : str
        OSM file (``.xml``/``.pbf``).
    nomenclature : str
        Nomenclature (e.g. ``'URBAN_ATLAS'``, ``'CORINE_LAND_COVER'``,
        ``'GLOBE_LAND_30'``).
    epsg : int
        Output EPSG code.
    outfile : str
        Output file.
    savedb : bool, optional
        Keep the PostgreSQL database.
    tmpfld : str, optional
        Temporary folder.
    overwrite_temp : bool, optional
        Overwrite the temporary folder.
    tmpfilesres : bool, optional
        Keep the intermediate files.

    Returns
    -------
    tuple
        (``outfile``, timings of each step).

    Raises
    ------
    ValueError
        If the OSM file, output folder or nomenclature is invalid.
    """

    # ************************************************************************ #
    # glass dependencies #
    # ************************************************************************ #
    from glass.cons.otol    import OTOL_LULC, nomenclature_id, module_osmtags
    from glass.cons.otol    import get_legend
    from glass.dtt.mge      import shps_to_shp
    from glass.ete.otol.vec import module_1, module_2, module_3_and_4, module_5
    from glass.ete.otol.vec import module_6, priority_rule
    from glass.it.db        import osm_to_psql
    from glass.pys.oss      import fprop, mkdir
    from glass.pys.tm       import now_as_str
    from glass.rd.shp       import shp_to_obj
    from glass.sql.db       import create_pgdb, drop_db
    from glass.wt.shp       import df_to_shp

    # ************************************************************************ #
    # Global Settings #
    # ************************************************************************ #
    if not os.path.exists(osm):
        raise ValueError(f'File with OSM DATA ({osm}) does not exist!')
    
    if not os.path.exists(os.path.dirname(outfile)):
        raise ValueError(f'{os.path.dirname(outfile)} does not exist!')
    
    # Check if outfile is a geopackage or not
    
    # Check if Nomenclature is valid
    nom_id = nomenclature_id(nomenclature)

    if not nom_id:
        raise ValueError(f'Nomenclature {nomenclature} does not exist!')
    
    # Get classes names
    leg_df = get_legend(nom_id, fid_col='fid')
    
    # Todo: check if EPSG is Projected or not

    # Workspace
    if tmpfld and not os.path.exists(tmpfld):
        ws = mkdir(tmpfld)
    elif tmpfld and os.path.exists(tmpfld):
        ws = tmpfld if not overwrite_temp else \
            mkdir(tmpfld, overwrite=True)
    
    else:
        ws = mkdir(os.path.join(
            os.path.dirname(osm),
            now_as_str(utc=True)
        ), overwrite=True)

    # Create intermediate geopackage
    tmpgpkg = os.path.join(ws, 'modules_res.gpkg')
    tmplyrs = []

    # ******************************************************************** #
    # Get OSM Tags that should be used in each OSM2LULC module #
    # ******************************************************************** #
    time_a = dt.datetime.now().replace(microsecond=0)
    mod_tags = module_osmtags(nom_id)

    time_b = dt.datetime.now().replace(microsecond=0)

    # ******************************************************************** #
    # Convert OSM file to PSQL DB #
    # ******************************************************************** #
    osm_db = create_pgdb(fprop(osm, 'fn', forceLower=True), overwrite=True)
    osm_db = osm_to_psql(osm, osm_db)

    time_c = dt.datetime.now().replace(microsecond=0)

    # ************************************************************************ #
    # MODULE 1 - Select and dissolve #
    # ************************************************************************ #
    mod1, log1 = module_1(mod_tags, osm_db, epsg, tmpgpkg, 'module_1')
    tmplyrs.append(mod1)

    time_d = dt.datetime.now().replace(microsecond=0)

    # ************************************************************************ #
    # MODULE 2 - Get Information About Roads Location #
    # ************************************************************************ #
    mod2, log2 = module_2(mod_tags, osm_db, epsg, tmpgpkg, 'module_2')
    tmplyrs.append(mod2)

    time_e = dt.datetime.now().replace(microsecond=0)

    # ************************************************************************ #
    # MODULE 3 - Area Upper than #
    # ************************************************************************ #
    if nom_id != 3:
        mod3, log3 = module_3_and_4(
            mod_tags, osm_db, epsg, tmpgpkg, 'module_3',
            upper=True
        )

        tmplyrs.append(mod3)
    
    else:
        mod3, log3 = None, None
    
    time_f = dt.datetime.now().replace(microsecond=0)

    # ************************************************************************ #
    # MODULE 4 - Area Lower than #
    # ************************************************************************ #
    if nom_id != 3:
        mod4, log4 = module_3_and_4(
            mod_tags, osm_db, epsg, tmpgpkg, 'module_4',
            upper=False
        )
        tmplyrs.append(mod4)
    
    else:
        mod4, log4 = None, None
    
    time_g = dt.datetime.now().replace(microsecond=0)

    # ************************************************************************ #
    # MODULE 5 - Get data from lines table (railway | waterway) #
    # ************************************************************************ #
    mod5, log5 = module_5(mod_tags, osm_db, epsg, tmpgpkg, 'module_5')

    tmplyrs.append(mod5)

    time_h = dt.datetime.now().replace(microsecond=0)

    # ************************************************************************ #
    # MODULE 6 - Assign untagged Buildings to tags #
    # ************************************************************************ #
    if nom_id != 3:
        mod6, log6 = module_6(mod_tags, osm_db, epsg, tmpgpkg, 'module_6')

        tmplyrs.append(mod6)
    else:
        mod6, log6 = None, None

    time_i = dt.datetime.now().replace(microsecond=0)

    # ************************************************************************ #
    # Merge Modules results in one layer #
    # ************************************************************************ #
    shps_to_shp(
        tmpgpkg, outfile, api="gpkg_to_gpkg",
        olyrname='osmtolulc_v1', gpkglyrs=tmplyrs
    )

    # Add classes names to the result produced before
    lulc_df = shp_to_obj(outfile, lyr='osmtolulc_v1')

    lulc_df = lulc_df.merge(
        leg_df, how='left',
        left_on=OTOL_LULC, right_on='fid'
    )

    lulc_df.drop('fid', axis=1, inplace=True)

    tmplyr = 'osmtolulc_v2'
    df_to_shp(lulc_df, outfile, layername=tmplyr)
    time_j = dt.datetime.now().replace(microsecond=0)

    # Apply priority rule
    priority_rule(
        outfile, nom_id, tmplyr, epsg, "lulc", osm_db, "osmtolulc_v3",
        tmpfiles=tmpfilesres
    )
    time_l = dt.datetime.now().replace(microsecond=0)

    # Export database if requested
    if savedb:
        from glass.sql.bkup import dump_db

        dump_db(osm_db, savedb, api='psql')
    
    # Delete database
    drop_db(osm_db)

    return outfile, {
        0 : ('get_modules_tags_classes', time_b - time_a),
        1 : ('osm_to_db', time_c - time_b),
        2 : ('module_1', time_d - time_c, log1),
        3 : ('module_2', time_e - time_d, log2),
        4 : None if not log3 else ('module_3', time_f - time_e, log3),
        5 : None if not log4 else ('module_4', time_g - time_f, log4),
        6 : ('module_5', time_h - time_g, log5),
        7 : None if not log6 else ('module_6', time_i - time_h, log5),
        8 : ('merge_classes', time_j - time_i),
        9 : ('priority_rule', time_l - time_j) 
    }

