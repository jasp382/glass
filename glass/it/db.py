"""
Load tables and geographic data into relational databases (PostgreSQL/PostGIS,
SQLite) and copy tables between databases.
"""

from __future__ import annotations

import os
from multiprocessing import Pool, cpu_count
from tqdm import tqdm


from glass.pys    import obj_to_lst, execmd
from glass.rd     import tbl_to_obj
from glass.wt.sql import df_to_db
from glass.pys.oss import fprop
from glass.sql.c import alchemy_engine


def tbl_to_db(tblFile: str | list[str], db: str, sqlTbl: str | list[str] | None,
              delimiter: str | None = None, encoding_: str = 'utf-8',
              sheet: str | int | None = None, isAppend: bool | None = None, api_db: str = 'psql',
              colsMap: dict[str, str] | None = None,
              mantain_map_cols: bool | None = None) -> str | list[str]:
    """
    Load one or more table files into database tables.

    Parameters
    ----------
    tblFile : str or list of str
        Table file(s) (CSV/TXT/TSV, dBase, Excel, ODS) or a folder with them.
    db : str
        Database name (PostgreSQL) or file (SQLite).
    sqlTbl : str or list of str or None
        Output table name(s), in the order of the files; file names are used
        when omitted.
    delimiter : str, optional
        Column separator; required for text files.
    encoding_ : str, default 'utf-8'
        Encoding of text files.
    sheet : str or int, optional
        Sheet of Excel files; required for ODS.
    isAppend : bool, optional
        If True, append to existing tables instead of replacing them.
    api_db : str, default 'psql'
        ``'psql'`` or ``'sqlite'``.
    colsMap : dict of {str: str}, optional
        Columns to rename ``{old: new}``.
    mantain_map_cols : bool, optional
        With ``colsMap``, drop the columns not in it.

    Returns
    -------
    str or list of str
        Name(s) of the created tables.

    Raises
    ------
    ValueError
        If a format is not supported or ``delimiter``/``sheet`` is missing.
    """
    
    from glass.pys.oss import fprop
    
    if os.path.isdir(tblFile):
        from glass.pys.oss import lst_ff
        
        tbls = lst_ff(tblFile)
    
    else:
        tbls = obj_to_lst(tblFile)
    
    outSQLTbl = obj_to_lst(sqlTbl)
    
    RTBL = []
    for i in range(len(tbls)):
        fp = fprop(tbls[i], ['fn', 'ff'])
        ff = fp['fileformat']
        fn = fp['filename']
    
        if ff == '.csv' or ff == '.txt' or ff == '.tsv':
            if not delimiter:
                raise ValueError((
                    "To convert TXT to DB table, you need to give a value for the "
                    "delimiter input parameter"
                ))
        
            __enc = 'utf-8' if not encoding_ else encoding_
        
            data = tbl_to_obj(
                tbls[i], _delimiter=delimiter, encoding_=__enc
            )
    
        elif ff == '.dbf':
            data = tbl_to_obj(tbls[i])
    
        elif ff == '.xls' or ff == '.xlsx':
            data = tbl_to_obj(tbls[i], sheet=sheet)
    
        elif ff == '.ods':
            if not sheet:
                raise ValueError((
                    "To convert ODS to DB table, you need to give a value "
                    "for the sheet input parameter"
                ))
        
            data = tbl_to_obj(tbls[i], sheet=sheet)
    
        else:
            raise ValueError(f'{ff} is not a valid table format!')
        
        if colsMap:
            if mantain_map_cols:
                data.drop(
                    [c for c in data.columns.values if c not in colsMap],
                    axis=1, inplace=True
                )
            
            data.rename(columns=colsMap, inplace=True)
    
        # Send data to database
        out_tbl = fn if not outSQLTbl else outSQLTbl[i] \
            if i+1 <= len(tbls) else fn
        
        _rtbl = df_to_db(
            db, data, out_tbl,
            append=isAppend, api=api_db
        )
        
        RTBL.append(_rtbl)
    
    return RTBL[0] if len(RTBL) == 1 else RTBL


def import_excel(_t: str, _db: str, otbl: str, _cols: str | list[str] | None = None,
                 chunksize: int = 5000) -> str:
    """
    Append the first sheet of an Excel file to a PostgreSQL table.

    Worker function of :func:`multixlsx_to_onetable`.

    Parameters
    ----------
    _t : str
        Excel file.
    _db : str
        Database name.
    otbl : str
        Destination table (must exist or will be created).
    _cols : str or list of str, optional
        Columns to read.
    chunksize : int, default 5000
        Rows per ``INSERT`` batch.

    Returns
    -------
    str
        Message with the file name and number of rows imported.

    Raises
    ------
    ValueError
        Wrapping any error raised while reading or writing.
    """
    try:
        pgengine = alchemy_engine(_db, api='psql', dbset='default')

        df = tbl_to_obj(_t, fields=_cols)

        df.to_sql(
            otbl, con=pgengine,
            if_exists="append",
            index=False,
            method='multi',
            chunksize=chunksize
        )

        return f"✅ {fprop(_t, 'fn')} importado ({df.shape[0]} linhas)"
        
    except Exception as e:
        raise ValueError(e)


def multixlsx_to_onetable(tbls: list[str], db: str, otbl: str,
                          cols: str | list[str] | None = None, chunks: int = 5000) -> list[str]:
    """
    Load many Excel files with the same structure into one PostgreSQL table,
    in parallel.

    The first file creates (replaces) the table; the others are appended by a
    process pool with half of the CPU cores.

    Parameters
    ----------
    tbls : list of str
        Excel files.
    db : str
        Database name.
    otbl : str
        Destination table.
    cols : str or list of str, optional
        Columns to read.
    chunks : int, default 5000
        Rows per ``INSERT`` batch.

    Returns
    -------
    list of str
        One message per appended file (empty if ``tbls`` is empty).
    """

    workers = max(1, int(cpu_count() / 2))

    if not len(tbls):
        return []

    pgcon = alchemy_engine(db, api='psql', dbset='default')
    _df = tbl_to_obj(tbls[0], fields=cols)

    _df.to_sql(
        otbl, con=pgcon,
        if_exists="replace",
        index=False,
        method='multi',
        chunksize=chunks
    )

    args = [(t, db, otbl, cols, chunks) for t in tbls[1:]]

    with Pool(workers) as pool:
        results = list(tqdm(pool.starmap(import_excel, args), total=len(tbls)-1))
    
    return results


def xlsx_to_db(xls: str, db: str, sheets: str | list[str], apidb: str = 'psql') -> str:
    """
    Load sheets of an Excel file into database tables named after the sheets.

    Parameters
    ----------
    xls : str
        Excel file.
    db : str
        Database name (PostgreSQL) or file (SQLite).
    sheets : str or list of str
        Sheets to load.
    apidb : str, default 'psql'
        ``'psql'`` or ``'sqlite'``.

    Returns
    -------
    str
        ``db``.
    """

    sheets = obj_to_lst(sheets)

    for s in sheets:
        d = tbl_to_obj(xls, sheet=s)

        df_to_db(db, d, s, api=apidb)
    
    return db


def db_to_db(db_a: str, db_b: str, typeDBA: str, typeDBB: str) -> None:
    """
    Copy all tables of a database into a new database (e.g. SQLite to
    PostgreSQL).

    Parameters
    ----------
    db_a : str
        Source database.
    db_b : str
        Destination database (created).
    typeDBA : str
        Type of ``db_a``: ``'sqlite'`` or ``'psql'``.
    typeDBB : str
        Type of ``db_b``: ``'sqlite'`` or ``'psql'``.
    """
    
    from glass.sql.q    import q_to_obj
    from glass.prop.sql import lst_tbl
    from glass.sql.db   import create_pgdb
    
    # List Tables in DB A
    tbls = lst_tbl(db_a, excludeViews=True, api=typeDBA)
    
    # Create database B
    db_b = create_pgdb(db_b, overwrite=False, api=typeDBB)
    
    # Table to Database B
    for tbl in tbls:
        df = q_to_obj(
            db_a, f"SELECT * FROM {tbl}", db_api=typeDBA
        )
        
        df_to_db(db_b, df, tbl, append=None, api=typeDBB)


def tbl_fromdb_todb(from_db: str, to_db: str, tables: str | list[str],
                    qForTbl: dict[str, str] | None = None, api: str = 'pandas') -> None:
    """
    Copy tables between two PostgreSQL databases.

    Parameters
    ----------
    from_db : str
        Source database.
    to_db : str
        Destination database.
    tables : str or list of str
        Tables to copy.
    qForTbl : dict of {str: str}, optional
        ``'pandas'`` only: query used to read a table, ``{table: query}``.
    api : str, default 'pandas'
        ``'pandas'`` (read and write with pandas) or ``'psql'`` (``pg_dump`` and
        restore).
    """
    
    api = 'pandas' if api != 'pandas' and api != 'psql' else api
    
    tables = obj_to_lst(tables)
    
    if api == 'pandas':
        from glass.sql.q import q_to_obj
    
        for table in tables:
            if not qForTbl:
                tblDf = q_to_obj(
                    from_db, f"SELECT * FROM {table}",
                    db_api='psql'
                )
        
            else:
                if table not in qForTbl:
                    tblDf = q_to_obj(
                        from_db, f"SELECT * FROM {table}",
                        db_api='psql'
                    )
            
                else:
                    tblDf = q_to_obj(from_db, qForTbl[table], db_api='psql')
        
            df_to_db(to_db, tblDf, table, api='psql')
    
    else:
        from glass.pys.oss  import mkdir, del_folder
        from glass.sql.bkup import dump_tbls
        from glass.sql.db   import restore_tbls
        
        tmpFolder = mkdir(
            os.path.dirname(os.path.abspath(__file__)), randName=True
        )
        
        # Dump 
        sqlScript = dump_tbls(from_db, tables, os.path.join(
            tmpFolder, "tables_data.sql"
        ))
            
        # Restore
        restore_tbls(to_db, sqlScript, tables)
        
        del_folder(tmpFolder)


def apndtbl_in_otherdb(db_a: str, db_b: str, tblA: str, tblB: str, mapCols: dict[str, str],
                       geomCol: str | None = None, srsEpsg: int | None = None,
                       con_a: str | None = None, con_b: str | None = None) -> str:
    """
    Append the rows of a table to a table of another PostgreSQL database.

    Parameters
    ----------
    db_a : str
        Source database.
    db_b : str
        Destination database.
    tblA : str
        Source table.
    tblB : str
        Destination table.
    mapCols : dict of {str: str}
        Columns to copy and their names in ``tblB``: ``{col_a: col_b}``.
    geomCol : str, optional
        Geometry column in ``tblA``.
    srsEpsg : int, optional
        EPSG code of the geometries (required with ``geomCol``).
    con_a : str, optional
        Connection profile of ``db_a``.
    con_b : str, optional
        Connection profile of ``db_b``.

    Returns
    -------
    str
        ``tblB``.
    """
    
    from glass.sql.q import q_to_obj

    cols = ", ".join(list(mapCols.keys()))
    
    df = q_to_obj(
        db_a, f"SELECT {cols} FROM {tblA}",
        db_api='psql', geomCol=geomCol, epsg=srsEpsg, dbset=con_a
    )
    
    # Change Names
    df.rename(columns=mapCols, inplace=True)
    
    if geomCol:
        for k in mapCols:
            if geomCol == k:
                geomCol = mapCols[k]
                break
    
    # Get Geom Type
    # Send data to other database
    if geomCol and srsEpsg:
        from glass.prop.shp import get_gtype
        
        gType = get_gtype(df, geomCol=geomCol, gisApi='pandas')
        
        df_to_db(
            db_b, df, tblB, append=True, api='psql', epsg=srsEpsg,
            geom_type=gType, col_geom=geomCol, dbset=con_b
        )
    
    else:
        df_to_db(db_b, df, tblB, append=True, api='psql', dbset=con_b)
    
    return tblB


def txts_to_db(folder: str, db: str, delimiter: str, __encoding: str = 'utf-8',
               apidb: str = 'psql', rewrite: bool | None = None) -> None:
    """
    Load every text table (``.txt``, ``.csv``, ``.tsv``) of a folder into a
    database, one table per file named after the file.

    Parameters
    ----------
    folder : str
        Folder with the files.
    db : str
        Database; created if it does not exist.
    delimiter : str
        Column separator.
    __encoding : str, default 'utf-8'
        Text encoding.
    apidb : str, default 'psql'
        ``'psql'`` or ``'sqlite'``.
    rewrite : bool, optional
        If True and the database exists, recreate it first.
    """
    
    from glass.pys.oss  import lst_ff, fprop
    from glass.prop.sql import db_exists

    if apidb == 'psql':
        from glass.sql.db import create_pgdb as create_db
    
    else:
        from glass.sql.db import create_sqlitedb as create_db
    
    if not db_exists(db):
        # Create database
        create_db(db, overwrite=None)
    
    else:
        if rewrite:
            create_db(db, overwrite=True)
    
    __files = lst_ff(folder, file_format=['.txt', '.csv', '.tsv'])
    
    """
    Send data to DB using Pandas
    """
    for __file in __files:
        tbl_to_db(
            __file, db, fprop(__file, 'fn'),
            delimiter=delimiter, encoding_=__encoding, api_db=apidb
        )


"""
GeoSpatial Data to GeoSpatial Database
"""

def shp_to_psql(dbname: str, shps: str | list[str], api: str = "pandas",
                tnames: dict | None = None, map_cols: dict[str, str] | None = None,
                srs: int | None = None, dbset: str = 'default', to_srs: int | None = None,
                fformat: str | list[str] | None = None, lyrname: dict | None = None,
                mantain_map_cols: bool | None = None, whr: str | dict | None = None,
                import_all_layers: bool | None = None) -> str | list[str]:
    """
    Load vector files into PostGIS tables.

    The database is created if it does not exist. Column names are converted to
    lower case.

    Parameters
    ----------
    dbname : str
        Database name.
    shps : str or list of str
        Vector file, list of files, or folder with files.
    api : str, default 'pandas'
        ``'pandas'`` (GeoPandas, appends to existing tables) or ``'ogr2ogr'``
        (geometries promoted to multi-part and forced to 2D; the command is
        logged to ``psqlimport.txt`` next to the source).
    tnames : dict, optional
        Output table names: ``{source: name}`` or ``{(source, layer): name}``.
        Layer names are used by default.
    map_cols : dict of {str: str}, optional
        ``'pandas'`` only: columns to rename.
    srs : int, optional
        EPSG code of the sources; read from each file if omitted.
    dbset : str, default 'default'
        Connection profile in ``glass/cons/con-postgresql.json``.
    to_srs : int, optional
        EPSG code to reproject to.
    fformat : str or list of str, optional
        Extensions to read when ``shps`` is a folder.
    lyrname : dict, optional
        Layers to import from multi-layer sources:
        ``{source: layer or [layers]}``. The first layer is used by default.
    mantain_map_cols : bool, optional
        With ``map_cols``, drop the columns not in it.
    whr : str or dict, optional
        ``'ogr2ogr'`` only: attribute filter, for all sources or per
        ``source``/``(source, layer)``.
    import_all_layers : bool, optional
        Import every layer of sources not listed in ``lyrname``.

    Returns
    -------
    str or list of str
        Name(s) of the created tables.

    Raises
    ------
    ValueError
        If ``srs`` is not an int, ``api`` is not supported or a source has no
        geometry column.
    """
    
    from glass.cons.psql import con_psql
    from glass.prj.obj   import df_prj
    from glass.prop.prj  import shp_epsg
    from glass.prop.sql  import lst_db
    from glass.pys       import obj_to_lst
    from glass.pys.oss   import lst_ff, fprop
    from glass.rd.shp    import shp_to_obj
    from glass.sql.db    import create_pgdb
    from glass.wt.sql    import df_to_db
    from glass.prop.df   import lst_layers
    
    apis = ["pandas", "ogr2ogr"]

    # If defined, srsEpsgCode must be a integer value
    if srs and type(srs) != int:
        raise ValueError('srs should be a integer value')
    
    if api not in apis:
        raise ValueError(
            f'api value is not valid. options are: {", ".join(apis)}'
        )
    
    # Check if we need to create db or not
    dbs = lst_db()

    if dbname not in dbs:
        create_pgdb(dbname, overwrite=None, use_template=True)
    
    # Check if shp is folder
    if type(shps) == list:
        pass
    else:
        if os.path.isdir(shps) and '.gdb' not in shps:
            shps = lst_ff(shps, file_format=fformat)

    
        else:
            shps = obj_to_lst(shps)
    
    # Relate each file with a layer and epsg
    d = []
    for shp in shps:
        lyrs = [] if not lyrname or shp not in lyrname \
            else obj_to_lst(lyrname[shp])
        
        if not len(lyrs):
            lyr_in_shp = lst_layers(shp)
            lyrs = [lyr_in_shp[0]] if not import_all_layers else \
                lyr_in_shp
        
        for i, l in enumerate(lyrs):
            if not tnames:
                tn = l
            
            else:
                if (shp, l) in tnames:
                    tn = tnames[(shp, l)]
                
                else:
                    if shp in tnames:
                        tn = tnames[shp] if len(lyrs) == 1 else \
                            f'{tnames[shp]}_{str(i)}'
                    
                    else:
                        tn = l
            
            if type(whr) == dict:
                if (shp, l) in whr:
                    _whr = whr[(shp, l)]
                
                else:
                    if shp in whr:
                        _whr = whr[shp]
                    
                    else:
                        _whr = None
            
            elif type(whr) == str:
                _whr = whr
            
            else:
                _whr = None
                
            d.append({
                'src'  : shp,
                'lyr'  : l,
                'epsg' : shp_epsg(shp, lyrname=l) if not srs else srs,
                'tbl'  : tn,
                'whr'  : _whr
            })
    
    # Import data
    tables = []
    for s in d:
        if api == "pandas":
            # SHP to DataFrame
            df = shp_to_obj(s['src'], lyr=s['lyr'])

            # Sanitize columns name
            if not map_cols:
                rname = {x : x.lower() for x in df.columns.values}
                
            else:
                if not mantain_map_cols:
                    rname = {
                        x : map_cols[x].lower() if x in map_cols else \
                        x.lower() for x in df.columns.values
                    }
                
                else:
                    rname= map_cols

                    df.drop(
                        [c for c in df.columns.values if c not in map_cols],
                        axis=1, inplace=True
                    )

            df.rename(columns=rname, inplace=True)
            
            if "geometry" in df.columns.values:
                gcol = "geometry"
            
            elif "geom" in df.columns.values:
                gcol = "geom"
            
            else:
                raise ValueError("No Geometry found in shp")
            
            # Project if necessary
            if to_srs and s['epsg'] != to_srs:
                df = df_prj(df, to_srs)
                tepsg = to_srs
            
            else:
                tepsg = s['epsg']
            
            # GeoDataFrame to PSQL
            df_to_db(
                dbname, df, s['tbl'], append=True, api='psql',
                epsg=tepsg, col_geom=gcol
            )
        
        elif api == 'ogr2ogr':
            con = con_psql()

            lstr = "" if not s["lyr"] else f' {s["lyr"]}'

            ssrs = "" if not to_srs or to_srs == s["epsg"] \
                else f" -s_srs EPSG:{str(s['epsg'])} -t_srs EPSG:{str(to_srs)}"
            
            _whr = "" if not s["whr"] else f' -where "{s["whr"]}"'

            cmd = (
                'ogr2ogr -f "PostgreSQL" "PG:dbname='
                f'\'{dbname}\' host=\'{con["HOST"]}\' port=\'{con["PORT"]}\' '
                f'user=\'{con["USER"]}\' password=\'{con["PASSWORD"]}\'" '
                f'-nln {s["tbl"]} {s["src"]}{lstr}{ssrs}{_whr} -unsetFid '
                f'-lco GEOMETRY_NAME=geom -nlt PROMOTE_TO_MULTI -dim 2'
            )

            ocmd = execmd(cmd)

            rep = os.path.join(os.path.dirname(s["src"]), 'psqlimport.txt')

            with open(rep, 'w') as _rep:
                _rep.write(cmd)
                _rep.write('\n\n\n=======================\n\n\n\n')

                _rep.write(ocmd)
        
        else: continue
        
        tables.append(s['tbl'])
    
    return tables[0] if len(tables) == 1 else tables


def rst_to_psql(rst: str, srs: int, dbname: str, sql_script: str | None = None) -> str:
    """
    Load a raster into PostGIS with ``raster2pgsql`` (100x100 tiles, spatial
    index and constraints).

    Parameters
    ----------
    rst : str
        Raster file.
    srs : int
        EPSG code.
    dbname : str
        Database name.
    sql_script : str, optional
        SQL file written by ``raster2pgsql``; defaults to ``<raster>.sql`` next
        to the raster.

    Returns
    -------
    str
        Table name (raster file name, in schema ``public``).
    """

    from glass.sql import psql_cmd
    
    rst_name = os.path.splitext(os.path.basename(rst))[0]
    
    if not sql_script:
        sql_script = os.path.join(os.path.dirname(rst), f'{rst_name}.sql')
    
    cmd = execmd((
        f'raster2pgsql -s {srs} -I -C -M {rst} -F -t 100x100 '
        f'public.{rst_name} > {sql_script}'
    ))
    
    psql_cmd(dbname, sql_script)
    
    return rst_name


def osm_to_psql(osmXml: str, osmdb: str, dbsetup: str = 'default',
                schema: str | None = None) -> str:
    """
    Load an OSM file into PostGIS with ``ogr2ogr`` (``other_tags`` as
    ``hstore``).

    Parameters
    ----------
    osmXml : str
        OSM file (``.osm`` or ``.pbf``).
    osmdb : str
        Database; created if it does not exist.
    dbsetup : str, default 'default'
        Connection profile in ``glass/cons/con-postgresql.json``.
    schema : str, optional
        Schema for the tables; created if needed.

    Returns
    -------
    str
        ``osmdb``.
    """
    
    from glass.cons.psql import con_psql
    from glass.prop.sql  import db_exists
    from glass.sql.q import exec_write_q

    is_db = db_exists(osmdb, dbset=dbsetup)

    if not is_db:
        from glass.sql.db import create_pgdb

        create_pgdb(osmdb, dbset=dbsetup)

    con = con_psql(db_set=dbsetup)

    #_schema  = '' if not schema else f' active_schema={schema}'
    schema_  = '' if not schema else f'-lco SCHEMA={schema} '

    if schema:
        exec_write_q(osmdb, f"CREATE SCHEMA IF NOT EXISTS {schema}")
    
    cmd = (
        f"ogr2ogr -f PostgreSQL \"PG:dbname="
        f"'{osmdb}' host='{con['HOST']}' port='{con['PORT']}' "
        f"user='{con['USER']}' password='{con['PASSWORD']}'\" "
        #f"{_schema}\" "
        f"{osmXml} {schema_}"
        "-lco COLUMN_TYPES=other_tags=hstore"
    )
    
    cmdout = execmd(cmd)
    
    return osmdb



def gpkg_lyr_attr_to_psql(gpkg: str, lyr: str, col: str, db: str,
                          tbl_bname: str | None = None) -> dict:
    """
    Split a GeoPackage layer by the values of a column and load each subset
    into its own PostGIS table.

    Parameters
    ----------
    gpkg : str
        GeoPackage.
    lyr : str
        Layer name.
    col : str
        Column whose distinct values define the subsets (numeric values
        expected in the ``-where`` filter).
    db : str
        Database name.
    tbl_bname : str, optional
        Prefix of the table names (``col`` if omitted); tables are named
        ``<prefix>_<value>``.

    Returns
    -------
    dict
        ``{value: table_name}``.
    """

    from glass.cons.psql import con_psql
    from glass.rd.shp    import shp_to_obj

    otbls = {}

    con = con_psql()

    tbl_bname = col if not tbl_bname else tbl_bname

    # Open data
    gdf = shp_to_obj(gpkg, lyr=lyr)

    # Get Attributes
    attrs = gdf[col].unique()

    for attr in attrs:
        ntbl = f"{tbl_bname}_{str(attr)}"

        cmd = (
            'ogr2ogr -f PostgreSQL "PG:dbname='
            f'\'{db}\' host=\'{con["HOST"]}\' port=\'{con["PORT"]}\' '
            f'user=\'{con["USER"]}\' password=\'{con["PASSWORD"]}\'" '
            f'-nln {ntbl} {gpkg} {lyr} '
            f'-where "\\"{col}\\" = {str(attr)}"'
        )

        ocmd = execmd(cmd)

        otbls[attr] = ntbl

    return otbls

