"""
Convert vector data between formats (OGR, GRASS GIS, databases,
GeoPackage) and create point files from tables with coordinates.
"""

from __future__ import annotations

import os

from glass.pys import execmd

def shp_to_shp(inshp: str, outshp: str, gapi: str = 'ogr', spatialite: bool | None = None,
               lyrname: str | None = None, oepsg: int | None = None,
               olyr: str | None = None) -> str:
    """
    Convert a vector file into another format.

    Parameters
    ----------
    inshp : str
        Input vector file.
    outshp : str
        Output file; the driver comes from the extension.
    gapi : str, default 'ogr'
        ``'ogr'``/``'ogr2ogr'`` (``ogr2ogr`` command) or ``'grass'`` (import and
        export polygons through a temporary GRASS location in the output
        folder).
    spatialite : bool, optional
        ``'ogr'`` with a ``.sqlite`` output: create a SpatiaLite database.
    lyrname : str, optional
        Input layer in multi-layer sources.
    oepsg : int, optional
        ``'ogr'`` only: EPSG code to reproject to (OSM inputs are EPSG:4326).
    olyr : str, optional
        ``'ogr'`` only: name of the output layer.

    Returns
    -------
    str
        ``outshp``.

    Raises
    ------
    ValueError
        If ``gapi`` is not supported.
    """
    
    if gapi == 'ogr' or gapi == 'ogr2ogr':
        from glass.prop.df import drv_name
        from glass.prop.prj import get_epsg
        from glass.pys.oss import fprop
        
        drv = drv_name(outshp)
    
        if drv == 'SQLite' and spatialite:
            splite = ' -dsco "SPATIALITE=YES"'
        else:
            splite = ''
        
        srs = ''
        if oepsg:
            ff = fprop(inshp, 'ff')

            if ff == '.pbf' or ff == '.xml':
                iepsg = 4326
            
            else:
                iepsg = get_epsg(inshp, lyrname=lyrname)

            if iepsg != oepsg:
               srs = f' -s_srs EPSG:{str(iepsg)} -t_srs EPSG:{str(oepsg)}' 

        lstr = "" if not lyrname else f' {lyrname}'
        olyrstr = "" if not olyr else f" -nln \"{olyr}\""
    
        cmd = f'ogr2ogr -f "{drv}" {outshp} {inshp}{lstr}{splite}{srs}{olyrstr}'
    
        # Run command
        cmdout = execmd(cmd)
    
    elif gapi == 'grass':
        # TODO identify input geometry type
        
        from glass.pys.oss  import fprop
        from glass.wenv.grs import grass_session
        from glass.prop.prj import get_epsg

        # Start GRASS GIS Session
        ws  = os.path.dirname(outshp)
        loc = f'loc_{fprop(outshp, "fn")}'
        epsg = get_epsg(inshp)

        gbase = grass_session(ws, loc=loc, srs=epsg)

        from glass.it.shp import grs_to_shp, shp_to_grs

        gshp = shp_to_grs(inshp, fprop(inshp, 'fn'))
        grs_to_shp(gshp, outshp, 'area')
    
    else:
        raise ValueError(f'Sorry, API {gapi} is not available')
    
    return outshp


def foldershp_to_foldershp(inFld: str, outFld: str, destiny_file_format: str,
                           file_format: str = '.shp', useApi: str = 'ogr') -> str:
    """
    Convert all vector files of a folder to another format.

    Parameters
    ----------
    inFld : str
        Input folder.
    outFld : str
        Output folder; created if it does not exist.
    destiny_file_format : str
        Output extension (e.g. ``'.gpkg'``).
    file_format : str, default '.shp'
        Extension of the input files.
    useApi : str, default 'ogr'
        API passed to :func:`shp_to_shp`.

    Returns
    -------
    str
        ``outFld``.
    """
    
    from glass.pys.oss import lst_ff, fprop
    
    if not os.path.exists(outFld):
        from glass.pys.oss import mkdir
        mkdir(outFld)
    
    geo_files = lst_ff(inFld, file_format=file_format)
    
    for f in geo_files:
        name = fprop(f, 'fn')

        ff = destiny_file_format if \
            destiny_file_format[0] == '.' else '.' + destiny_file_format
        
        shp_to_shp(f, os.path.join(outFld, f'{name}{ff}'), gapi=useApi)
    
    return outFld


def pointXls_to_shp(xlsFile: str, outShp: str, x_col: str, y_col: str, epsg: int,
                    sheet: str | int | None = None) -> str:
    """
    Create a point file from an Excel table with X and Y columns.

    Parameters
    ----------
    xlsFile : str
        Excel file.
    outShp : str
        Output vector file.
    x_col : str
        X column.
    y_col : str
        Y column.
    epsg : int
        EPSG code of the coordinates.
    sheet : str or int, optional
        Sheet; first sheet if omitted.

    Returns
    -------
    str
        ``outShp``.
    """
    
    from glass.rd     import tbl_to_obj
    from glass.it.pd  import pnt_dfwxy_to_geodf
    from glass.wt.shp import df_to_shp
    
    # XLS TO PANDAS DATAFRAME
    dataDf = tbl_to_obj(xlsFile, sheet=sheet)
    
    # DATAFRAME TO GEO DATAFRAME
    geoDataDf = pnt_dfwxy_to_geodf(dataDf, x_col, y_col, epsg)
    
    # GEODATAFRAME TO ESRI SHAPEFILE
    df_to_shp(geoDataDf, outShp)
    
    return outShp


def tblpnt_to_shp(tbl: str, shp: str, xcol: str, ycol: str, epsg: int,
    outepsg: int | None = None, sheet: str | int | None = None, delimiter: str = '\t',
    noheaders: bool | None = None, noheaderscols: list[str] | None = None) -> str:
    """
    Create a point file from any table file with X and Y columns.

    Parameters
    ----------
    tbl : str
        Table file (text, Excel, ODS, dBase).
    shp : str
        Output vector file.
    xcol : str
        X column.
    ycol : str
        Y column.
    epsg : int
        EPSG code of the coordinates.
    outepsg : int, optional
        EPSG code to reproject to.
    sheet : str or int, optional
        Sheet of Excel/ODS files.
    delimiter : str, default '\t'
        Column separator of text files.
    noheaders : bool, optional
        Text files: the first line is data, not a header.
    noheaderscols : list of str, optional
        With ``noheaders``, names given to the columns, in order.

    Returns
    -------
    str
        ``shp``.
    """

    from glass.rd      import tbl_to_obj
    from glass.it.pd   import pnt_dfwxy_to_geodf
    from glass.prj.obj import df_prj
    from glass.wt.shp  import df_to_shp

    df = tbl_to_obj(
        tbl, _delimiter=delimiter,
        csvheader=True if not noheaders else None,
        sheet=sheet
    )

    if noheaders and noheaderscols:
        ncols = len(list(df.columns.values))
        cols_name = {
            i : noheaderscols[i] for i in range(ncols)
        }

        df.rename(columns=cols_name, inplace=True)
    
    df = pnt_dfwxy_to_geodf(df, xcol, ycol, epsg)

    if outepsg and epsg != outepsg:
        df = df_prj(df, outepsg)

        epsg = outepsg

    df_to_shp(df, shp)

    return shp


"""
GRASS GIS conversions
"""

def shp_to_grs(ilyr: str, olyr: str | None = None,
               filterByReg: bool | None = None,
               lyrname: str | None = None,
               asCMD: bool | None = None,
               whr: str | None = None) -> str:
    """
    Import a vector file into the current GRASS GIS mapset (``v.in.ogr -o``).

    Parameters
    ----------
    ilyr : str
        Vector file.
    olyr : str, optional
        Name of the GRASS vector; ``lyrname`` or the lower-case file name if
        omitted.
    filterByReg : bool, optional
        If True, import only features in the current region (``-r``).
    lyrname : str, optional
        Layer in multi-layer sources.
    asCMD : bool, optional
        If True, run as a shell command instead of through ``pygrass``.
    whr : str, optional
        SQL ``WHERE`` condition to filter features.

    Returns
    -------
    str
        Name of the GRASS vector.
    """

    from glass.pys.oss import fprop

    if not olyr:
        olyr = lyrname if lyrname else fprop(ilyr, 'fn', forceLower=True)
    
    if not asCMD:
        from grass.pygrass.modules import Module
        
        f = 'o' if not filterByReg else 'ro'
        
        m = Module(
            "v.in.ogr", input=ilyr, layer=lyrname,
            output=olyr, flags=f, where=whr,
            overwrite=True, run_=False, quiet=True
        )
        
        m()
    
    else:
        from glass.pys import execmd

        f = " -r" if filterByReg else ""
        lyr = '' if not lyrname else f" layer={lyrname}"
        _whr = '' if not whr else f" where=\"{whr}\""
        
        rcmd = execmd((
            f"v.in.ogr input={ilyr}{lyr} "
            f"output={olyr} -o{f}{_whr} --overwrite --quiet"
        ))
    
    return olyr


def grs_to_shp(ilyr: str, olyr: str, geomtype: str, lyrn: int = 1,
               ascmd: bool = True, asMultiPart: bool | None = None,
               lname: str | None = None) -> str:
    """
    Export a GRASS GIS vector to a file (``v.out.ogr``).

    Parameters
    ----------
    ilyr : str
        GRASS vector.
    olyr : str
        Output file: ``.shp``, ``.gml`` or ``.gpkg`` (an existing GeoPackage is
        updated).
    geomtype : str
        Feature type to export: ``'point'``, ``'line'``, ``'area'``, ...
    lyrn : int, default 1
        GRASS layer number.
    ascmd : bool, default True
        If True, run as a shell command; otherwise through ``pygrass``.
    asMultiPart : bool, optional
        If True, export multi-part features (``-m``).
    lname : str, optional
        Name of the output layer.

    Returns
    -------
    str
        ``olyr``.
    """
    
    from glass.prop.df import grs_shp_drv
    from glass.pys.oss import fprop
    
    vecDriv = grs_shp_drv()
    outEXT  = fprop(olyr, 'ff')
    geoff   = vecDriv[outEXT]

    _update = True if geoff == 'GPKG' and \
        os.path.exists(olyr) else None
    
    if not ascmd:
        from grass.pygrass.modules import Module
        
        __flg = None if not asMultiPart and not _update else (
            f'{"m" if asMultiPart else ""}'
            f'{"u" if _update else ""}'
        )
        
        m = Module(
            "v.out.ogr", input=ilyr, type=geomtype, output=olyr,
            format=geoff, flags=__flg, layer=lyrn,
            output_layer=lname,
            overwrite=True, run_=False, quiet=True
        )
        
        m()
    
    else:
        from glass.pys import execmd
        
        mp    = " -m" if asMultiPart else ""
        up    = " -u" if _update else ""
        olyrn = '' if not lname else f" output_layer={lname}"
 
        rcmd = execmd((
            f"v.out.ogr input={ilyr} type={geomtype} "
            f"output={olyr} format={geoff} "
            f"layer={lyrn}{olyrn}{mp}{up} "
            "--overwrite --quiet"  
        ))
    
    return olyr


"""
Database Table to Shape
"""

def dbtbl_to_shp(db: str, tbl: str, geom_col: str | None, outShp: str, where: str | None = None,
                 inDB: str = 'psql', notTable: bool | None = None, filterByReg: bool | None = None,
                 tableIsQuery: bool | None = None, api: str = 'psql', epsg: int | None = None,
                 dbset: str = 'default', olyr: str | None = None) -> str:
    """
    Export a database table or query to a vector file or GRASS vector.

    Parameters
    ----------
    db : str
        Database name (PostgreSQL) or file (SQLite).
    tbl : str
        Table name, or a query with ``tableIsQuery``.
    geom_col : str or None
        Geometry column.
    outShp : str
        Output file, or GRASS vector name with ``api='grass'`` (requires an
        active GRASS session).
    where : str, optional
        ``'grass'`` only: SQL condition.
    inDB : str, default 'psql'
        ``'grass'`` only: ``'psql'`` or ``'sqlite'``.
    notTable : bool, optional
        ``'grass'`` only: do not create the attribute table (``-t``).
    filterByReg : bool, optional
        ``'grass'`` only: import only features in the region (``-r``).
    tableIsQuery : bool, optional
        If True, ``tbl`` is a ``SELECT`` query.
    api : str, default 'psql'
        ``'psql'``/``'sqlite'`` (GeoPandas), ``'pgsql2shp'``, ``'grass'``
        (``v.in.ogr``) or ``'ogr2ogr'``.
    epsg : int, optional
        ``'psql'``/``'sqlite'``: EPSG code of the geometries.
    dbset : str, default 'default'
        Connection profile in ``glass/cons/con-postgresql.json``.
    olyr : str, optional
        ``'ogr2ogr'`` only: output layer name (file name if omitted). An
        existing GeoPackage is updated.

    Returns
    -------
    str
        ``outShp``.

    Raises
    ------
    ValueError
        If ``api`` is not supported.
    """

    from glass.wt.shp    import df_to_shp
    from glass.pys       import execmd
    from glass.cons.psql import con_psql
    
    if api == 'grass':
        db_con = con_psql(db_set=dbset)
        
        whr = "" if not where else f" where=\"{where}\""
        t = " -t" if notTable else ""
        r = " -r" if filterByReg else ""

        cmd_str = (
            f"v.in.ogr input=\"PG:host={db_con['HOST']} "
            f"dbname={db} user={db_con['USER']} "
            f"password={db_con['PASSWORD']} "
            f"port={db_con['PORT']}\" output={outShp} "
            f"layer={tbl} geometry={geom_col}"
            f"{whr}{t}{r} -o --overwrite --quiet"
        ) if inDB == 'psql' else (
            f"v.in.ogr -o input={db} "
            f"layer={tbl} output={outShp}"
            f"{whr}{' -t' if notTable else ''}"
            f"{' -r' if filterByReg else ''}"
        ) if inDB == 'sqlite' else None
        
        rcmd = execmd(cmd_str)
    
    elif api == 'pgsql2shp':
        db_con = con_psql(db_set=dbset)
            
        geom = '' if not geom_col else f' -g {geom_col}'
        t    = tbl if not tableIsQuery else f'"{tbl}"'
            
        outcmd = execmd((
            f"pgsql2shp -f {outShp} -h {db_con['HOST']} "
            f"-u {db_con['USER']} -p {db_con['PORT']} "
            f"-P {db_con['PASSWORD']} -k"
            f"{geom} {db} {t}"
        ))
        
    elif api == 'psql' or api == 'sqlite':
        from glass.sql.q import q_to_obj
            
        q = f"SELECT * FROM {tbl}" if not tableIsQuery else tbl
            
        df = q_to_obj(
            db, q, db_api=api, geomCol=geom_col, epsg=epsg,
            dbset=dbset
        )
            
        outsh = df_to_shp(df, outShp)
    
    elif api == 'ogr2ogr':
        from glass.prop.df import drv_name
        from glass.pys.oss import fprop

        cdb = con_psql(db_set=dbset)

        drv = drv_name(outShp)

        up = "" if drv != 'GPKG' else f" -update -append" \
            if os.path.exists(outShp) else ""
        
        otbl = olyr if olyr else fprop(outShp, 'fn')

        qtbl = f"\"{tbl}\"" if not tableIsQuery else f"-sql \"{tbl}\""
        
        cmd = (
            f"ogr2ogr{up} -f \"{drv}\" {outShp} -nln \"{otbl}\" "
            f"PG:\"dbname='{db}' host='{cdb['HOST']}' port='{cdb['PORT']}' "
            f"user='{cdb['USER']}' password='{cdb['PASSWORD']}'\" "
            f"{qtbl}"
        )

        ocmd = execmd(cmd)
        
    else:
        raise ValueError((
            'api value must be \'psql\', \'sqlite\' or \'pgsql2shp\''))
    
    return outShp


"""
Something to GeoPackage
"""


def shps_to_gpkg(in_shps: str | list[str], gpkg: str, shp_ff: str = '.shp',
                 tbl_name: str | None = None) -> str:
    """
    Add vector files as layers of a GeoPackage (``ogr2ogr``).

    Parameters
    ----------
    in_shps : str or list of str
        Vector file, list of files or folder.
    gpkg : str
        GeoPackage; created if it does not exist.
    shp_ff : str, default '.shp'
        Extension of the files to read when ``in_shps`` is a folder.
    tbl_name : str, optional
        Layer name for the first file; file names are used otherwise.

    Returns
    -------
    str
        ``gpkg``.
    """

    from glass.pys.oss import fprop

    if type(in_shps) == list:
        shps = in_shps
    
    elif os.path.isdir(in_shps):
        from glass.pys.oss import lst_ff

        # List Feature Classes
        shps = lst_ff(in_shps, file_format='.shp' if not shp_ff else shp_ff)
    
    else:
        # Assuming in_shps as a file
        shps = [in_shps]
    
    new_cmd = "ogr2ogr -f \"GPKG\" {} -nln \"{}\" {}"
    upd_cmd = "ogr2ogr -update -append -f \"GPKG\" {} -nln \"{}\" {}"

    for s in range(len(shps)):
        if tbl_name and not s:
            tname = tbl_name
        else:
            tname = fprop(shps[s], 'fn')
        
        if not s and not os.path.exists(gpkg):
            rcmd = execmd(new_cmd.format(gpkg, tname, shps[s]))
        else:
            rcmd = execmd(upd_cmd.format(gpkg, tname, shps[s]))

    return gpkg


def db_to_gpkg(db: str, gpkg: str, otbl: str | list[str] | None = None,
               tbls: str | list[str] | None = None) -> str:
    """
    Export PostgreSQL tables as layers of a GeoPackage (``ogr2ogr``).

    Parameters
    ----------
    db : str
        Database name.
    gpkg : str
        GeoPackage; layers are appended if it exists.
    otbl : str or list of str, optional
        Layer names, one per table; table names are used otherwise.
    tbls : str or list of str, optional
        Tables to export; all tables of the database if omitted.

    Returns
    -------
    str
        ``gpkg``.
    """

    from glass.cons.psql import con_psql
    from glass.prop.sql  import lst_tbl
    from glass.pys       import obj_to_lst

    cdb = con_psql()

    tbls = lst_tbl(db, excludeViews=True, api='psql') \
        if not tbls else obj_to_lst(tbls)

    otbl = tbls if not otbl else [otbl] if len(tbls) == 1 and \
        type(otbl) == str else otbl if type(otbl) == list and\
        len(otbl) == len(tbls) else tbls

    up = " -update -append" if os.path.exists(gpkg) \
        else ""
    
    for i in range(len(tbls)):
        if i == 1:
            up = " -update -append"
        
        cmd = (
            f"ogr2ogr{up} -f \"GPKG\" {gpkg} -nln \"{otbl[i]}\" "
            f"PG:\"dbname='{db}' host='{cdb['HOST']}' port='{cdb['PORT']}' "
            f"user='{cdb['USER']}' password='{cdb['PASSWORD']}'\" "
            f"\"{tbls[i]}\""
        )

        ocmd = execmd(cmd)

    return gpkg


def gdb_to_gpkg(gdb: str, layers: str | list[str], gpkg: str) -> str:
    """
    Copy feature classes of a File Geodatabase into a new GeoPackage.

    Parameters
    ----------
    gdb : str
        File Geodatabase (``.gdb`` folder).
    layers : str or list of str
        Feature classes to copy.
    gpkg : str
        Output GeoPackage.

    Returns
    -------
    str
        ``gpkg``.
    """

    from glass.pys import obj_to_lst

    lyrs = obj_to_lst(layers)

    for i in range(len(lyrs)):
        up = " -update -append" if i else ""

        cmd = (
            f"ogr2ogr{up} -f \"GPKG\" {gpkg} -nln \"{lyrs[i]}\" "
            f"{gdb} {lyrs[i]} -dsco DRIVER=FileGDB"
        )

        rcmd = execmd(cmd)

    return gpkg

