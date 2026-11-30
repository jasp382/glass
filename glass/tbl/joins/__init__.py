"""
Custom Joins
"""

from __future__ import annotations

import os
import pandas as pd


from glass.rd.shp   import shp_to_obj
from glass.rd       import tbl_to_obj
from glass.wt       import obj_to_tbl
from glass.wt.shp   import df_to_shp, obj_to_shp
from glass.prop.prj import get_epsg



def join_fields(tleft: str, pk_left: str, right_tbls: dict[str, dict], out: str,
                leftSheet: str | int | None = None, leftDelimiter: str = ';',
                _how: str = 'inner', norelval: object = None, oepsg: int | None = None) -> str:
    """
    Join columns of one or more tables (files) to a main table and write the
    result.

    Parameters
    ----------
    tleft : str
        Main table or vector file.
    pk_left : str
        Key column of the main table, or ``'index'`` to use the row number.
    right_tbls : dict of {str: dict}
        Table path -> options: ``'fk'`` (key column, required), ``'cols'``
        (columns to keep), ``'newnames'`` (new names for ``cols``), ``'sheet'``,
        ``'delimiter'``, ``'isbgri'`` (strip ``'`` from the key) and
        ``'forcenum'`` (convert columns to numbers).
    out : str
        Output file (vector or table, by extension).
    leftSheet : str or int, optional
        Sheet of the main table.
    leftDelimiter : str, default ';'
        Delimiter of the main table (text files).
    _how : str, default 'inner'
        Join type (``pandas.merge``).
    norelval : object, optional
        Value for rows without relation.
    oepsg : int, optional
        EPSG code of the output (taken from the inputs if omitted).

    Returns
    -------
    str
        ``out``.
    """

    from glass.prop.df import is_shp
    from glass.pys import obj_to_lst
    from glass.pys.oss import fprop
    from glass.prop.prj import df_epsg

    ioshp = is_shp(out)

    # Read main table
    ishp = is_shp(tleft)

    mdf = shp_to_obj(tleft) if ishp else tbl_to_obj(
        tleft, _delimiter=leftDelimiter,
        encoding_='utf-8', sheet=leftSheet
    )

    if not oepsg and ishp:
        oepsg = df_epsg(ishp)

    if pk_left == "index":
        mdf['fidpk'] = mdf.index + 1
        pk_left = 'fidpk'
    
    # Force PK to String
    mdf[pk_left] = mdf[pk_left].astype(str)

    # Open Right tables
    for f in right_tbls:
        rname = fprop(f, 'fn')
        ris_shp = is_shp(f)

        fk = right_tbls[f]['fk']

        dlm = ';' if "delimiter" not in right_tbls[f] else \
            right_tbls[f]["delimiter"]
        
        sht = None if "sheet" not in right_tbls[f] else \
            right_tbls[f]["sheet"]
        
        ibgri = None if "isbgri" not in right_tbls[f] else \
            right_tbls[f]["isbgri"]
        
        fnum = None if "forcenum" not in right_tbls[f] else \
            right_tbls[f]["forcenum"]
        
        newnam = None if "newnames" not in right_tbls[f] else \
            obj_to_lst(right_tbls[f]["newnames"])

        rdf = shp_to_obj(f) if ris_shp else tbl_to_obj(
            f, _delimiter=dlm, encoding_='utf-8',
            sheet=sht
        )

        if not oepsg and ris_shp and ioshp:
            oepsg = df_epsg(rdf, "geometry")

        rdf[fk] = rdf[fk].astype(str)

        if ibgri:
            rdf[fk] = rdf[fk].str.replace("'", "")

        if "cols" in right_tbls[f]:
            rcols = obj_to_lst(right_tbls[f]["cols"])

            dc = [c for c in rdf.columns.values if c not in rcols and c != fk]

            rdf.drop(dc, axis=1, inplace=True)

            if newnam and len(newnam) == len(rcols):
                rncols = {rcols[i] : newnam[i] for i in range(len(rcols))}

                rdf.rename(columns=rncols, inplace=True)

        rdf.rename(columns={fk : f"{rname}_fk"}, inplace=True)

        # Force numeric columns to be numeric
        if fnum:
            for c in rdf.columns.values:
                if c == f"{rname}_fk":
                    continue

                rdf[c] = pd.to_numeric(rdf[c], errors='ignore')

        mdf = mdf.merge(
            rdf, how=_how, left_on=pk_left,
            right_on=f"{rname}_fk"
        )

        # Replace Nan if necessary
        if norelval != None:
            for c in rdf.columns.values:
                mdf[c] = mdf[c].fillna(norelval)

        mdf.drop([f"{rname}_fk"], axis=1, inplace=True)

    obj_to_shp(mdf, 'geometry', oepsg, out) if ioshp else \
        obj_to_tbl(mdf, out)

    return out




def join_attr_by_distance(mainTable: str, joinTable: str, workGrass: str, epsg_code: int, output: str) -> str:
    """
    Join to each feature the attributes of the nearest feature of another layer
    (GRASS GIS ``v.distance``).

    Parameters
    ----------
    mainTable : str
        Main vector file.
    joinTable : str
        Vector file whose attributes are joined.
    workGrass : str
        Folder for the GRASS GIS location.
    epsg_code : int
        EPSG code.
    output : str
        Output vector file.

    Returns
    -------
    str
        ``output``.
    """
    
    from glass.wenv.grs import grass_session
    from glass.it.pd    import df_to_geodf
    from glass.pys.oss  import fprop
    
    # Create GRASS GIS Location
    grassBase = grass_session(workGrass, loc='join_loc', srs=epsg_code)
    
    # Import some GRASS GIS tools
    from glass.gp.prox import grs_near as near
    from glass.it.shp  import shp_to_grs, grs_to_shp
    
    # Import data into GRASS GIS
    grsMain = shp_to_grs(mainTable, fprop(
        mainTable, 'fn', forceLower=True)
    ); grsJoin = shp_to_grs(joinTable, fprop(
        joinTable, 'fn', forceLower=True)
    )
    
    # Get distance from each feature of mainTable to the nearest feature
    # of the join table
    near(grsMain, grsJoin, nearCatCol="tocat", nearDistCol="todistance")
    
    # Export data from GRASS GIS
    ogrMain = grs_to_shp(grsMain, os.path.join(
        workGrass, 'join_loc', f'{grsMain}_grs.shp'), None, asMultiPart=True
    ); ogrJoin = grs_to_shp(grsJoin, os.path.join(
        workGrass, 'join_loc', f'{grsJoin}_grs.shp'), None, asMultiPart=True)
    
    dfMain = shp_to_obj(ogrMain)
    dfJoin = shp_to_obj(ogrJoin)
    
    dfResult = dfMain.merge(dfJoin, how='inner',
                            left_on='tocat', right_on='cat')
    
    dfResult.drop(["geometry_y", "cat_y"], axis=1, inplace=True)
    dfResult.rename(columns={"cat_x" : "cat_grass"}, inplace=True)
    
    dfResult["tocat"]     = dfResult["tocat"] - 1
    dfResult["cat_grass"] = dfResult["cat_grass"] - 1
    
    dfResult = df_to_geodf(dfResult, "geometry_x", epsg_code)
    
    df_to_shp(dfResult, output)
    
    return output


def joinLines_by_spatial_rel_raster(mainLines: str, mainId: str, joinLines: str,
                                    joinCol: str, outfile: str, epsg: int) -> str:
    """
    Join to each line the value of the line of another layer that overlaps it
    the most, using a raster overlay (GRASS GIS ``r.cross``).

    Parameters
    ----------
    mainLines : str
        Main line file.
    mainId : str
        Id column of the main lines.
    joinLines : str
        Lines whose value is joined.
    joinCol : str
        Integer column of ``joinLines`` to join.
    outfile : str
        Output file.
    epsg : int
        EPSG code.

    Returns
    -------
    str
        ``outfile``.
    """
    
    from glass.dtt.toshp import shpext_to_boundshp
    from glass.dtt.rst.torst import shp_to_rst
    from glass.it.pd     import df_to_geodf
    from glass.wenv.grs  import grass_session
    from glass.pd.joins  import join_dfs
    from glass.pd.agg    import df_groupBy
    from glass.pys.oss   import fprop, mkdir
    
    workspace = mkdir(os.path.join(
        os.path.dirname(mainLines, 'tmp_dt')
    ))
    
    # Create boundary file
    boundary = shpext_to_boundshp(
        mainLines, os.path.join(workspace, "bound.shp"),
        epsg
    )
    
    boundRst = shp_to_rst(boundary, None, 5, -99, os.path.join(
        workspace, "rst_base.tif"), epsg=epsg, api='pygdal')
    
    # Start GRASS GIS Session
    gbase = grass_session(workspace, loc="grs_loc", srs=boundRst)
    
    from glass.rst.local     import combine
    from glass.prop.rst      import san_report_combine
    from glass.it.shp        import shp_to_grs, grs_to_shp
    from glass.dtt.rst.torst import grsshp_to_grsrst as shp_to_rst
    
    # Add data to GRASS GIS
    mainVector = shp_to_grs(
        mainLines, fprop(mainLines, 'fn', forceLower=True))
    joinVector = shp_to_grs(
        joinLines, fprop(joinLines, 'fn', forceLower=True))
    
    mainRst = shp_to_rst(mainVector, mainId, f"rst_{mainVector}")
    joinRst = shp_to_rst(joinVector, joinCol, f"rst_{joinVector}")
    
    combRst = combine(mainRst, joinRst, "combine_rst", api="pygrass")
    
    combine_data = san_report_combine(combRst, UNITS="c")
    
    combDf = pd.DataFrame(combine_data, columns=[
        "comb_cat", "rst_1", "rst_2", "ncells"
    ])
    combDf = combDf[combDf["rst_2"] != '0']
    combDf["ncells"] = combDf["ncells"].astype(int)
    
    gbdata = df_groupBy(combDf, ["rst_1"], "MAX", "ncells")
    
    fTable = join_dfs(gbdata, combDf, ["rst_1", "ncells"], ["rst_1", "ncells"])
    
    fTable["rst_2"] = fTable["rst_2"].astype(int)
    fTable = df_groupBy(
        fTable, ["rst_1", "ncells"],
        STAT='MIN', STAT_FIELD="rst_2"
    )
    
    mainLinesCat = grs_to_shp(
        mainVector, os.path.join(workspace, mainVector + '.shp'), 'line')
    
    mainLinesDf = shp_to_obj(mainLinesCat)
    
    resultDf = join_dfs(
        mainLinesDf, fTable, "cat", "rst_1",
        onlyCombinations=None
    )
    
    resultDf.rename(columns={"rst_2" : joinCol}, inplace=True)
    
    resultDf = df_to_geodf(resultDf, "geometry", epsg)
    
    df_to_shp(resultDf, outfile)
    
    return outfile


"""
Do Joins and stuff with excel tables
"""


def loop_join_shp_tbl(mfolder: str, shpname: str, tblname: str, shp_pk: str, tbl_fk: str, oname: str) -> None:
    """
    Run :func:`join_fields` (left join, ``-1`` for no relation) in each sub-
    folder of a folder.

    Parameters
    ----------
    mfolder : str
        Folder.
    shpname : str
        Name of the vector file in each sub-folder.
    tblname : str
        Name of the table to join.
    shp_pk : str
        Key of the vector file.
    tbl_fk : str
        Key of the table.
    oname : str
        Name of the output file.
    """

    from glass.pys.oss import lst_fld

    folders = lst_fld(mfolder)

    for f in folders:
        right_ = {
            os.path.join(f, tblname) : {'fk' : tbl_fk}
        }
        join_fields(
            os.path.join(f, shpname), shp_pk,
            right_, os.path.join(f, oname),
            _how="left", norelval=-1
        )


def loop_join_shp_tbl_sameid(fa: str, fb: str, of: str, apk: str, bfk: str, oname: str, tbff: str = '.dbf') -> list[str]:
    """
    Join shapefiles of one folder with tables of another folder paired by the
    integer id at the end of their names (``name_<id>``).

    Parameters
    ----------
    fa : str
        Folder with shapefiles.
    fb : str
        Folder with tables.
    of : str
        Output folder (created if needed).
    apk : str
        Key of the shapefiles.
    bfk : str
        Key of the tables.
    oname : str
        Prefix of the outputs (``<oname>_<id>.shp``).
    tbff : str, default '.dbf'
        Extension of the tables.

    Returns
    -------
    list of str
        Output files.
    """

    from glass.pys.oss import lst_ff, lst_fld, mkdir

    fld = lst_fld(os.path.dirname(of), name=True)

    if os.path.basename(of) not in fld:
        mkdir(of, overwrite=False)

    # List tables in folder a
    # assuming file id is the last part of the filename
    # {filename}_{id}.shp
    # id must be an integer

    a_tbl = pd.DataFrame([{
        'aid'  : int(f.split('.')[0].split('_')[-1]),
        'atbl' : f
    } for f in lst_ff(
        fa, rfilename=True, file_format='.shp'
    )])

    # List tables in folder b
    b_tbl = pd.DataFrame([{
        'bid'  : int(f.split('.')[0].split('_')[-1]),
        'btbl' : f
    } for f in lst_ff(
        fb, rfilename=True, file_format=tbff
    )])

    # Join two dataframes
    jt = a_tbl.merge(b_tbl, how='inner', left_on='aid', right_on='bid')

    # Join tables
    ot = []
    for i, r in jt.iterrows():
        right_ = {
            os.path.join(fb, r.btbl) : {'fk' : bfk}
        }
        outt = join_fields(
            os.path.join(fa, r.atbl), apk,
            right_,
            os.path.join(of, f"{oname}_{str(r.aid)}.shp"),
            _how="left", norelval=-1
        )

        ot.append(outt)

    return ot


def calc_mean_samecol_sevshp(intbls: str | list[str], pk: str, meancol: str, output: str, tformat: str = '.shp') -> str:
    """
    Compute, for each key, the mean of a numeric column present in several
    tables.

    Parameters
    ----------
    intbls : str or list of str
        Folder or list of files.
    pk : str
        Key column.
    meancol : str
        Numeric column.
    output : str
        Output table.
    tformat : str, default '.shp'
        Extension of the files when ``intbls`` is a folder.

    Returns
    -------
    str
        ``output``.

    Raises
    ------
    ValueError
        If ``intbls`` is neither a folder nor a list.
    """

    if os.path.isdir(intbls):
        from glass.pys.oss import lst_ff

        tbls = lst_ff(intbls, file_format='.shp' if not tformat else tformat)
    
    else:
        if type(intbls) == list:
            tbls = intbls
        else:
            raise ValueError('intbls has an invalid value')
    
    # Read data
    dfs = [shp_to_obj(t) for t in tbls]

    # Drop uncessary cols
    mantain_cols = [pk, meancol]
    for d in range(len(dfs)):
        dfs[d].drop([
            c for c in dfs[d].columns.values if c not in mantain_cols
        ], axis=1, inplace=True)

        if d:
            dfs[d].rename(columns={
                pk      : f"{pk}_{str(d)}",
                meancol : f"{meancol}_{str(d)}"
            }, inplace=True)
    
    # Join all DFS
    main_df = dfs[0]

    for d in range(1, len(dfs)):
        main_df = main_df.merge(
            dfs[d], how='outer', left_on=pk,
            right_on=f"{pk}_{str(d)}"
        )

        main_df[meancol] = main_df[meancol] + main_df[meancol + "_" + str(d)]
    
    # Get mean
    main_df[meancol] = main_df[meancol] / len(dfs)

    # Drop uncessary cols
    drop_cols = []
    for d in range(1, len(dfs)):
        drop_cols.append(f"{pk}_{str(d)}")
        drop_cols.append(f"{meancol}_{str(d)}")
    
    main_df.drop(drop_cols, axis=1, inplace=True)

    # Export Result
    obj_to_tbl(main_df, output)

    return output


def field_sum_two_tables(tableOne: str, tableTwo: str, joinFieldOne: str, joinFieldTwo: str,
                         field_to_sum: str, outTable: str) -> str:
    """
    Sum, by key, the same column of two tables (keys present in only one table
    keep their value).

    Parameters
    ----------
    tableOne : str
        First table.
    tableTwo : str
        Second table.
    joinFieldOne : str
        Key of the first table.
    joinFieldTwo : str
        Key of the second table.
    field_to_sum : str
        Column to sum.
    outTable : str
        Output table.

    Returns
    -------
    str
        ``outTable``.
    """
    
    from glass.pd.joins import sum_field_of_two_tables
    
    # Open two tables
    df_one = tbl_to_obj(tableOne)
    df_two = tbl_to_obj(tableTwo)
    
    # Do it!
    outDf = sum_field_of_two_tables(
        df_one, joinFieldOne,
        df_two, joinFieldTwo,
        field_to_sum
    )
    
    obj_to_tbl(outDf, outTable)
    
    return outTable


def field_sum_by_table_folder(folderOne: str, joinFieldOne: str, folderTwo: str, joinFieldTwo: str,
                              sum_field: str, outFolder: str) -> None:
    """
    Run :func:`field_sum_two_tables` for the Excel tables with the same name in
    two folders.

    Parameters
    ----------
    folderOne : str
        First folder.
    joinFieldOne : str
        Key of the first tables.
    folderTwo : str
        Second folder.
    joinFieldTwo : str
        Key of the second tables.
    sum_field : str
        Column to sum.
    outFolder : str
        Output folder.
    """
    
    from glass.pys.oss import lst_ff, fprop
    
    tablesOne = lst_ff(folderOne, file_format=['.xls', '.xlsx'])
    tablesTwo = lst_ff(folderTwo, file_format=['.xls', '.xlsx'])
    
    for table in tablesOne:
        table_name = fprop(table, 'fn')
        
        for __table in tablesTwo:
            __table_name = fprop(__table, 'fn')
            
            if table_name == __table_name:
                field_sum_two_tables(
                    table, __table, joinFieldOne, joinFieldTwo, sum_field,
                    os.path.join(outFolder, os.path.basename(table))
                )
                
                break


def rows_tbla_notin_tblb(ta: str, tb: str, pka: str, pkb: str, out: str) -> str:
    """
    Write the features of A whose key has no match in B.

    Parameters
    ----------
    ta : str
        Vector file A.
    tb : str
        Vector file B.
    pka : str
        Key of A.
    pkb : str
        Key of B.
    out : str
        Output vector file.

    Returns
    -------
    str
        ``out``.
    """

    epsg = get_epsg(ta)

    # Open Shapes
    dfa = shp_to_obj(ta)
    dfb = shp_to_obj(tb)

    # Rename all columns in table_b
    cols = {c : f"b_{c}" for c in dfb.columns.values}
    dfb.rename(columns=cols, inplace=True)
    pkb = f"b_{pkb}"

    # Join
    res = dfa.merge(dfb, how='left', left_on=pka, right_on=pkb)

    # Get no relation records
    res = res[res[pkb].isna()]

    # Delete unecessary cols
    res.drop(list(cols.values()), axis=1, inplace=True)

    # Write result
    obj_to_shp(res, 'geometry', epsg, out)

    return out


def copy_fields_based_on_table(shp: str, jshp: str, pk: str, fk: str, auxtbl: str, auxsheet: str | int,
                               old_names: str, new_names: str, oshp: str) -> str:
    """
    Copy columns from one vector file to another, choosing and renaming them
    according to an auxiliary table.

    Parameters
    ----------
    shp : str
        Destination vector file.
    jshp : str
        Source vector file.
    pk : str
        Key of ``shp``.
    fk : str
        Key of ``jshp``.
    auxtbl : str
        Auxiliary table.
    auxsheet : str or int
        Sheet of the auxiliary table.
    old_names : str
        Column of the auxiliary table with the columns to copy.
    new_names : str
        Column of the auxiliary table with their new names.
    oshp : str
        Output vector file.

    Returns
    -------
    str
        ``oshp``.
    """

    xlsdf = tbl_to_obj(auxtbl, sheet=auxsheet)

    cols = xlsdf[old_names].tolist()
    new  = xlsdf[new_names].tolist()

    right_ = {
        jshp : {'fk' : fk, 'cols' : cols, 'newnames' : new}
    }

    join_fields(
        shp, pk, right_,
        oshp, _how='left'
    )

    return oshp


def nton_to_table(left_t: str, right_t: str, right_sheet: str | int, rel_t: str, rel_sheet: str | int,
                  otable: str, left_pk: str, left_fk: str, right_pk: str, right_fk: str) -> str:
    """
    Flatten a many-to-many relation into one vector file (one row per related
    pair).

    Parameters
    ----------
    left_t : str
        Left vector file.
    right_t : str
        Right table.
    right_sheet : str or int
        Sheet of the right table.
    rel_t : str
        Relation table.
    rel_sheet : str or int
        Sheet of the relation table.
    otable : str
        Output vector file.
    left_pk : str
        Key of the left table.
    left_fk : str
        Column of the relation table pointing to the left table.
    right_pk : str
        Key of the right table.
    right_fk : str
        Column of the relation table pointing to the right table.

    Returns
    -------
    str
        ``otable``.
    """

    epsg = get_epsg(left_t)

    left_df = shp_to_obj(left_t)

    right_df = tbl_to_obj(right_t, sheet=right_sheet)

    rel_df = tbl_to_obj(rel_t, rel_sheet)

    # Join rel with right
    rel_df = rel_df.merge(
        right_df, how='inner',
        left_on=right_fk, right_on=right_pk
    )

    # Join freg with data
    left_df = left_df.merge(
        rel_df, how='left',
        left_on=left_pk, right_on=left_fk
    )

    obj_to_shp(left_df, 'geometry', epsg, otable)

    return otable

