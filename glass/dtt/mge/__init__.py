"""
Multi-Files to Single File
"""

from __future__ import annotations

import os

from glass.pys import execmd


def vpatch(shps: list[str], outshp: str) -> str:
    """
    Merge GRASS GIS vectors (``v.patch``).

    Parameters
    ----------
    shps : list of str
        GRASS vectors.
    outshp : str
        Output GRASS vector.

    Returns
    -------
    str
        ``outshp``.
    """

    rcmd = execmd((
        f"v.patch input={','.join(shps)} output={outshp} "
        "--overwrite --quiet"
    ))
    
    return outshp


def shps_to_shp(shps: str | list[str], outShp: str, api: str = "ogr2ogr", fformat: str = '.shp',
                dbname: str | None = None, olyrname: str | None = None,
                gpkglyrs: list[str] | None = None) -> str:
    """
    Merge several vector files (or the layers of a GeoPackage) into one.

    Parameters
    ----------
    shps : str or list of str
        Files, or a folder; a GeoPackage for ``'gpkg_to_gpkg'``.
    outShp : str
        Output file (or PostgreSQL table name for ``psql``).
    api : str, default "ogr2ogr"
        ``'ogr2ogr'``, ``'gpkg_to_gpkg'``, ``'pandas'``, ``'psql'`` or
        ``'grass'``.
    fformat : str, default '.shp'
        Extension of the files when ``shps`` is a folder.
    dbname : str, optional
        PostgreSQL database (``psql``).
    olyrname : str, optional
        Output layer name (GeoPackage).
    gpkglyrs : list of str, optional
        Layers to merge (``gpkg_to_gpkg``; all by default).

    Returns
    -------
    str
        ``outShp``.

    Raises
    ------
    ValueError
        If ``shps`` is invalid or ``api`` is unknown.
    """

    from glass.prop.df import drv_name
    from glass.pys.oss import fprop

    if type(shps) != list and api != 'gpkg_to_gpkg':
        # Check if is dir
        if os.path.isdir(shps):
            from glass.pys.oss import lst_ff
            # List shps in dir
            shps = lst_ff(shps, file_format=fformat)
        
        else:
            raise ValueError((
                'shps should be a list with paths for Feature Classes or a path to '
                'folder with Feature Classes'
            ))

    
    if api == "ogr2ogr":
        
        out_drv = drv_name(outShp)

        if out_drv == 'GPKG':
            olyr = olyrname if olyrname else fprop(outShp, 'fn')

            cmd = (
                f'ogr2ogr -f "{out_drv}" {outShp} -nln {olyr} '
                f'{shps[0]}'
            )
        
        else:
            olyr = ''
            cmd = f'ogr2ogr -f "{out_drv}" {outShp} {shps[0]}'
        
        # Create output and copy some features of one layer (first in shps)
        cmdout = execmd(cmd)
        
        # Append remaining layers
        lcmd = []
        for i in range(1, len(shps)):
            if out_drv == 'GPKG':
                cmd = (
                    f'ogr2ogr -f "{out_drv}" -update -append {outShp} '
                    f'-nln {olyr} {shps[i]}'
                )
            
            else:
                cmd = f'ogr2ogr -f "{out_drv}" -update -append {outShp} {shps[i]}'
            
            ocmd = execmd(cmd)

            lcmd.append(ocmd)
    
    elif api == 'gpkg_to_gpkg':
        from glass.prop.df import lst_layers

        # List GeoPackage layers
        layers = lst_layers(shps) if not gpkglyrs else \
            gpkglyrs

        # Get out Drive 
        drv = drv_name(outShp)

        olyrname = fprop(outShp, 'fn', forceLower=True) \
            if not olyrname else olyrname

        ocmd = execmd((
            f'ogr2ogr -f "{drv}" {outShp} -nln {olyrname} '
            f'{shps} {layers[0]}'
        ))

        ocmds = [execmd((
            f'ogr2ogr -f "{drv}" -update -append {outShp} '
            f'-nln {olyrname} {shps} {layers[i]}'
        )) for i in range(1, len(layers))]
    
    elif api == 'pandas':
        """
        Merge SHP using pandas
        """
        
        import pandas as pd
        from glass.rd.shp import shp_to_obj
        from glass.wt.shp import df_to_shp
        
        if type(shps) != list:
            raise ValueError('shps should be a list with paths for Feature Classes')
        
        dfs = [shp_to_obj(shp) for shp in shps]

        result = pd.concat(dfs, ignore_index=True)
        
        df_to_shp(result, outShp)
    
    elif api == 'psql':
        from glass.sql.tbl import tbls_to_tbl, del_tables
        from glass.it.db   import shp_to_psql

        if not dbname:
            from glass.sql.db import create_pgdb

            create_pgdb(dbname)

        pg_tbls = shp_to_psql(dbname, shps, api="ogr2ogr")

        if os.path.isfile(outShp):
            outbl = fprop(outShp, 'fn')
        
        else:
            outbl = outShp

        tbls_to_tbl(dbname, pg_tbls, outbl)

        if outbl != outShp:
            from glass.it.shp import dbtbl_to_shp

            dbtbl_to_shp(
                dbname, outbl, 'geom', outShp, inDB='psql',
                api="pgsql2shp"
            )

        del_tables(dbname, pg_tbls)
    
    elif api == 'grass':
        from glass.wenv.grs import grass_session
        from glass.pys.oss  import lst_ff
        from glass.prop.prj import shp_epsg

        lshps = lst_ff(shps, file_format='.shp')
        
        epsg = shp_epsg(lshps[0])

        gwork = os.path.dirname(outShp)
        outshpname = fprop(outShp, "fn")
        loc   = f'loc_{outshpname}'
        gbase = grass_session(gwork, loc=loc, srs=epsg)

        from glass.it.shp import shp_to_grs, grs_to_shp

        # Import data
        gshps = [shp_to_grs(s, asCMD=True) for s in lshps]

        patch = vpatch(gshps, outshpname)

        grs_to_shp(patch, outShp, "area")
       
    else:
        raise ValueError(f"{api} API is not available")
    
    return outShp


def same_attr_to_shp(inShps: str | list[str], col: str, outFolder: str, basename: str = "data_",
                     res_as_dict: bool | None = None) -> dict | list[str]:
    """
    Merge several files with a common column and write one file per value of
    that column.

    Parameters
    ----------
    inShps : str or list of str
        Files or folder.
    col : str
        Column.
    outFolder : str
        Output folder.
    basename : str, default "data_"
        Prefix of the outputs.
    res_as_dict : bool, optional
        Return a value -> file dict instead of a list.

    Returns
    -------
    dict or list of str
        Output files.
    """
    
    from glass.pys.oss import mkdir, del_folder
    from glass.pys.tm import now_as_str
    from glass.dtt.split import split_shp_by_attr

    tmpfld = mkdir(os.path.join(outFolder, now_as_str()), overwrite=True)

    shpall = shps_to_shp(
        inShps, os.path.join(tmpfld, 'alldata.shp'),
        api="ogr2ogr"
    )

    nshps = split_shp_by_attr(
        shpall, col, outFolder,
        _format='.shp', outname=basename
    )

    del_folder(tmpfld)

    return nshps if res_as_dict else list(nshps.values())


def merge_sameshp_in_diffld(folder: str, fname: str, oshp: str) -> str:
    """
    Merge the files with the same name found in each sub-folder of a folder.

    Parameters
    ----------
    folder : str
        Folder.
    fname : str
        File name in each sub-folder.
    oshp : str
        Output file.

    Returns
    -------
    str
        ``oshp``.
    """

    from glass.pys.oss import lst_fld

    shps = [os.path.join(f, fname) for f in lst_fld(folder)]

    _ = shps_to_shp(shps, oshp, api='pandas')

    return oshp

