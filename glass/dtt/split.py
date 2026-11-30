"""
Splitting with OGR
"""

from __future__ import annotations

import os

from glass.pys.oss import fprop


def splitShp_by_range(shp: str, nrFeat: int, outFolder: str) -> list[str]:
    """
    Split a vector file into files with at most ``nrFeat`` features.

    Parameters
    ----------
    shp : str
        Input file.
    nrFeat : int
        Features per file.
    outFolder : str
        Output folder.

    Returns
    -------
    list of str
        Output files.
    """
    
    from glass.prop.shp   import feat_count, lst_shpcols
    from glass.dtt.filter import sel_by_attr
    
    rowsN = feat_count(shp, gisApi='ogr')
    
    nrShp = int(rowsN / float(nrFeat)) + 1 if nrFeat != rowsN else 1
    
    fields = lst_shpcols(shp)
    
    offset = 0
    exportedShp = []
    for i in range(nrShp):
        f = fprop(shp, ['fn', 'ff'], forceLower=True)

        fn, ff = f['filename'], f['fileformat']

        cols = ', '.join(fields)

        q = (
            f"SELECT {cols}, geometry "
            f"FROM {fn} "
            f"ORDER BY {cols} "
            f"LIMIT {str(nrFeat)} OFFSET {str(offset)}"
        )
        
        outShp = sel_by_attr(
            shp, q,
            os.path.join(outFolder, f"{fn}_{str(i)}{ff}"),
            api_gis='ogr'
        )
        
        exportedShp.append(outShp)
        offset += nrFeat
    
    return exportedShp


def eachfeat_to_newshp(inShp: str, outFolder: str, epsg: int | None = None, idCol: str | None = None,
                       idIsName: bool | None = None) -> list[str]:
    """
    Write each feature to its own file.

    Parameters
    ----------
    inShp : str
        Input file.
    outFolder : str
        Output folder.
    epsg : int, optional
        EPSG code (from the file by default).
    idCol : str, optional
        Column used in the names (FID by default).
    idIsName : bool, optional
        Name each file only by the ``idCol`` value.

    Returns
    -------
    list of str
        Output files.
    """
    
    from osgeo          import ogr
    from glass.prop.df  import drv_name
    from glass.prop.shp import get_gtype, lst_shpcols
    from glass.tbl.lyr  import copy_flds
    
    inDt = ogr.GetDriverByName(
        drv_name(inShp)).Open(inShp)
    
    lyr = inDt.GetLayer()
    
    # Get SRS for the output
    if not epsg:
        from glass.prop.prj import shp_sref
        srs = shp_sref(lyr)
    
    else:
        from glass.prop.prj import sref_from_epsg
        srs = sref_from_epsg(epsg)
    
    # Get fields name
    fields = lst_shpcols(lyr)
    
    # Get Geometry type
    geomCls = get_gtype(inShp, gisApi='ogr', name=None, py_cls=True)
    
    # Read features and create a new file for each feature
    res_shp = []
    for feat in lyr:
        # Create output
        ff = fprop(inShp, ['fn', 'ff'])
        fname, ffmt = ff['filename'], ff['fileformat']

        if idIsName and idCol:
            shpname = f"{str(feat.GetField(idCol))}{ffmt}"

        else:
            fid = str(feat.GetFID()) if not idCol else str(feat.GetField(idCol))
            shpname = f"{fname}_{fid}{ffmt}"

        newShp = os.path.join(outFolder, shpname)
        
        newData = ogr.GetDriverByName(
            drv_name(newShp)).CreateDataSource(newShp)
        
        newLyr = newData.CreateLayer(
            fprop(newShp, 'fn'), srs, geom_type=geomCls
        )
        
        # Copy fields from input to output
        copy_flds(lyr, newLyr)
        
        newLyrDefn = newLyr.GetLayerDefn()
        
        # Create new feature
        newFeat = ogr.Feature(newLyrDefn)
        
        # Copy geometry
        geom = feat.GetGeometryRef()
        newFeat.SetGeometry(geom)
        
        # Set fields attributes
        for fld in fields:
            newFeat.SetField(fld, feat.GetField(fld))
        
        # Save feature
        newLyr.CreateFeature(newFeat)
        
        newFeat.Destroy()
        
        del newLyr
        newData.Destroy()

        if newShp not in res_shp:
            res_shp.append(newShp)
    
    return res_shp


def shpcols_to_shp(inshp: str, tbl: str, col_cols: str | list[str], outcolname: str, outfolder: str) -> str:
    """
    For each column listed in a table, write a copy of the vector file keeping
    only that column, renamed to a common name.

    Parameters
    ----------
    inshp : str
        Input file.
    tbl : str
        Table listing column names.
    col_cols : str or list of str
        Column(s) of ``tbl`` with the names.
    outcolname : str
        New name of the kept column.
    outfolder : str
        Output folder (``<column>.shp``).

    Returns
    -------
    str
        ``outfolder``.
    """

    from glass.pys    import obj_to_lst
    from glass.rd.shp import shp_to_obj
    from glass.rd     import tbl_to_obj
    from glass.wt.shp import df_to_shp

    dfshp = shp_to_obj(inshp)
    dfcols = tbl_to_obj(tbl)

    col_cols = obj_to_lst(col_cols)

    refcols = []
    for cc in col_cols:
        refcols.extend(dfcols[cc].tolist())

    for i, r in dfcols.iterrows():
        for cc in col_cols:
            newdf = dfshp.copy()

            dc = [c for c in refcols if c != r[cc]]

            if outcolname in list(newdf.columns.values):
                dc.append(outcolname)

            newdf.drop(dc, axis=1, inplace=True)

            newdf.rename(columns={
                r[cc] : outcolname
            }, inplace=True)

            df_to_shp(newdf, os.path.join(outfolder, r[cc] + '.shp'))
    
    return outfolder



def split_shp_by_attr(inshp: str, attr: str, outdir: str, ilyr: str | None = None, _format: str | None = None,
                      outname: str | None = None, valinname: bool | None = None) -> dict:
    """
    Write one file (or GeoPackage layer) per value of a column (``ogr2ogr``).

    Parameters
    ----------
    inshp : str
        Input file (or ``<gdb>/<layer>``).
    attr : str
        Column.
    outdir : str
        Output folder or GeoPackage.
    ilyr : str, optional
        Input layer.
    _format : str, optional
        Output extension (``.gpkg`` writes layers to one GeoPackage).
    outname : str, optional
        Prefix of the outputs.
    valinname : bool, optional
        Use the value instead of a counter in the names.

    Returns
    -------
    dict
        Value -> output file or layer.

    Raises
    ------
    ValueError
        If the output format cannot be found.
    """
    
    from glass.rd.shp  import shp_to_obj
    from glass.prop.df import drv_name
    from glass.pys     import execmd

    # Sanitize file format
    if not _format:
        off = fprop(inshp, 'ff') if os.path.isdir(outdir) \
            else fprop(outdir, 'ff')
    
    else:
        off = _format if _format[0] == '.' else '.' + _format
    
    if not off:
        raise ValueError('No File Format for outputs')

    is_gpkg = True if off == '.gpkg' else None

    # Get table name for the SQL queries
    if '.gdb' in inshp and not ilyr:
        isrc = os.path.dirname(inshp)

        ilyr = os.path.basename(inshp)

        if isrc[-4:] != '.gdb':
            isrc = os.path.dirname(isrc)
        
    else:
        isrc = inshp
        ilyr = fprop(inshp, 'fn') if not ilyr else ilyr
    
    # SHP TO DF
    gdf = shp_to_obj(isrc, lyr=ilyr)
    
    # Get values in attr
    attrs = gdf[attr].unique()
    
    # Export Features with the same value
    # in attr to a new File/Layer
    bname = ilyr if not outname else outname

    shps_res = {}
    i = 0
    for val in attrs:
        fid = str(i) if not valinname else str(val)

        _val = str(val) if type(val) != str else f"'{val}'"

        sql = (
            f"-dialect sqlite -sql \"SELECT * FROM {ilyr} "
            f"WHERE {attr}={_val}\""
        )

        if is_gpkg:
            out = os.path.join(outdir, f"{bname}.gpkg") \
                if os.path.isdir(outdir) else outdir
            
            lyr = f"{bname}_{fid}"

            drv = drv_name(out)

            if not os.path.exists(out):
                cmd = (
                    f"ogr2ogr -f \"{drv}\" {out} -nln "
                    f"{lyr} {isrc} {sql}"
                    #f"-where \"\"{attr}\" = {_val}\""
                )
            
            else:
                cmd = (
                    f"ogr2ogr -f \"{drv}\" -update -append "
                    f"{out} -nln {lyr} {isrc} {sql} "
                    #f"-where \"\"{attr}\" = {_val}\""
                )
        
        else:
            out = os.path.join(outdir, f"{bname}_{fid}{off}") \
                if os.path.isdir(outdir) else os.path.dirname(outdir)
            
            lyr = None

            drv = drv_name(out)

            cmd = (
                f"ogr2ogr -f \"{drv}\" {out} {isrc} {sql}"
                #f"-where \"\"{attr}\" = {_val}\""
            )
        
        ocmd = execmd(cmd)
        
        shps_res[val] = out if not lyr else lyr
        
        i += 1
    
    return shps_res

