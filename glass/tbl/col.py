"""
Columns
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd
    import pandas as pd



def add_fields(tbl: str, fields: dict[str, int | str], lyrN: int = 1, api: str = 'ogr') -> None:
    """
    Add fields to a table or vector layer.

    Parameters
    ----------
    tbl : str
        Vector file (``ogr``/``ogrinfo``) or GRASS vector
        (``grass``/``pygrass``).
    fields : dict
        Field name -> type. OGR type constants (``ogr.OFTString``...) for
        ``'ogr'``; SQL types (``'VARCHAR(20)'``, ``'INT'``, ``'DOUBLE
        PRECISION'``, ``'DATE'``) for the other APIs.
    lyrN : int, default 1
        GRASS layer number.
    api : str, default 'ogr'
        ``'ogr'``, ``'ogrinfo'``, ``'grass'`` or ``'pygrass'``.

    Raises
    ------
    ValueError
        If ``fields`` is not a dict, the file does not exist or ``api`` is
        unknown.
    """

    if type(fields) != dict:
        raise ValueError('Fields argument should be a dict')

    import os

    if api == 'ogr':
        from osgeo         import ogr
        from glass.prop.df import drv_name
        from glass.tbl.lyr import fields_to_lyr

        if os.path.exists(tbl) and os.path.isfile(tbl):
            # Open table in edition mode
            __table = ogr.GetDriverByName(drv_name(
                tbl)).Open(tbl, 1)
            
            # Get Layer
            lyr = __table.GetLayer()

            # Add fields to layer
            lyr = fields_to_lyr(lyr, fields)

            del lyr
            __table.Destroy()
        
        else:
            raise ValueError('File path does not exist')
    
    elif api == 'ogrinfo':
        from glass.pys     import execmd
        from glass.pys.oss import fprop

        tname = fprop(tbl, 'fn')

        for fld in fields:
            sql = f'ALTER TABLE {tname} ADD COLUMN {fld} {fields[fld]};'

            outcmd = execmd(f'ogrinfo {tbl} -sql "{sql}"')
    
    elif api == 'grass':
        from glass.pys import execmd

        for fld in fields:
            rcmd = execmd((
                f"v.db.addcolumn map={tbl} layer={lyrN} "
                f"columns=\"{fld} {fields[fld]}\" --quiet"
            ))
    
    elif api == 'pygrass':
        from grass.pygrass.modules import Module

        for fld in fields:
            c = Module(
                "v.db.addcolumn", map=tbl, layer=lyrN,
                columns=f'{fld} {fields[fld]}',
                run_=False, quiet=True
            )

            c()
    
    else:
        raise ValueError(f'API {api} is not available')


def fields_to_tbls(inFolder: str, fields: dict[str, int], tbl_format: str = '.shp') -> None:
    """
    Add the same fields to every table of a folder (OGR).

    Parameters
    ----------
    inFolder : str
        Folder.
    fields : dict of {str: int}
        Field name -> OGR type.
    tbl_format : str, default '.shp'
        Extension of the files to change.
    """
    
    from glass.pys.oss import lst_ff
    
    tables = lst_ff(inFolder, file_format=tbl_format)
    
    for table in tables:
        add_fields(table, fields, api='ogr')


def del_cols(lyr: str, cols: str | list[str], api: str = 'grass', lyrn: int = 1) -> str:
    """
    Drop columns from the attribute table of a GRASS GIS vector
    (``v.db.dropcolumn``).

    Parameters
    ----------
    lyr : str
        GRASS vector.
    cols : str or list of str
        Columns to drop.
    api : str, default 'grass'
        ``'grass'`` (shell) or ``'pygrass'``.
    lyrn : int, default 1
        Layer number.

    Returns
    -------
    str
        ``lyr``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """

    from glass.pys import obj_to_lst

    cols = obj_to_lst(cols)

    if api == 'grass':
        from glass.pys import execmd

        rcmd = execmd((
            f"v.db.dropcolumn map={ lyr} layer={str(lyrn)} "
            f"columns={','.join(cols)} --quiet"
        ))
    
    elif api == 'pygrass':
        from grass.pygrass.modules import Module

        m = Module(
            "v.db.dropcolumn", map=lyr, layer=lyrn,
            columns=cols, quiet=True, run_=True
        )
    
    else:
        raise ValueError(f"API {api} is not available")

    return lyr


def rn_cols(inShp: str, columns: dict[str, str], api: str = 'ogr2ogr') -> str:
    """
    Rename columns of a vector file or GRASS GIS vector.

    Parameters
    ----------
    inShp : str
        Vector file (``ogr2ogr``, overwritten in place) or GRASS vector.
    columns : dict of {str: str}
        Old name -> new name.
    api : str, default 'ogr2ogr'
        ``'ogr2ogr'``, ``'grass'`` or ``'pygrass'``.

    Returns
    -------
    str
        ``inShp``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """
    
    if api == "ogr2ogr":
        import os
        from glass.pys.oss    import fprop
        from glass.pys.oss    import del_file, lst_ff
        from glass.dtt.filter import sel_by_attr
        from glass.prop.col   import lst_cols
        
        # List Columns
        cols = lst_cols(inShp)
        for c in cols:
            if c in columns:
                continue
            else:
                columns[c] = c
        
        columns["geometry"] = "geometry"

        # Get inShp Folder
        inshpfld = os.path.dirname(inShp)

        # Get inShp Filename and format
        inshpname = fprop(inShp, 'fn')

        # Temporary output
        output = os.path.join(inshpfld, inshpname + '_xtmp.shp')

        cols = ", ".join([f"{c} AS {columns[c]}" for c in columns])
        
        # Rename columns by selecting data from input
        outShp = sel_by_attr(
            inShp, f"SELECT {cols} FROM {inshpname}",
            output, api_gis='ogr'
        )
        
        # Delete Original file
        infiles = lst_ff(inshpfld, filename=inshpname)
        del_file(infiles)
        
        # Rename Output file
        oufiles = lst_ff(inshpfld, filename=inshpname + '_xtmp')
        for f in oufiles:
            os.rename(f, os.path.join(inshpfld, inshpname + fprop(f, 'ff')))
    
    elif api == 'grass':
        from glass.pys import execmd

        for col in columns:
            rcmd = execmd((
                f"v.db.renamecolumn map={inShp} layer=1 "
                f"column={col},{columns[col]}"
            ))
    
    elif api == 'pygrass':
        from grass.pygrass.modules import Module

        for col in columns:
            func = Module(
                "v.db.renamecolumn", map=inShp,
                column=f"{col},{columns[col]}",
                quiet=True, run_=False
            )
            func()
    
    else:
        raise ValueError(f"{api} is not available")
    
    return inShp


"""
Update data in Table Field
"""


def update_cols(table: str, upcol: str, nval: dict[str | int | float, str | list[str] | None]) -> None:
    """
    Update a column of a vector/table file with ``ogrinfo`` (SQLite dialect).

    Parameters
    ----------
    table : str
        Input file.
    upcol : str
        Column to update.
    nval : dict
        New value -> SQL condition (a list of conditions is joined with ``OR``;
        ``None`` updates every row).
    """
    
    from glass.pys import execmd
    from glass.pys.oss import fprop

    tn = fprop(table, 'fn')
    
    for v in nval:
        whr = "" if not nval[v] else \
            f" WHERE {nval[v] if type(nval[v]) != list else ' OR '.join(nval[v])}"
        
        val = str(v) if type(v) != str else f"'{str(v)}'"

        q = f"UPDATE {tn} SET {upcol}={val}{whr}"
    
        ogrinfo = f'ogrinfo {table} -dialect sqlite -sql "{q}"'
    
        # Run command
        outcmd = execmd(ogrinfo)


def filename_to_col(tables: str, new_field: str, table_format: str = '.dbf') -> None:
    """
    Add a column with the file name to one table or to every table of a folder.

    Parameters
    ----------
    tables : str
        Table file or folder.
    new_field : str
        Name of the new column.
    table_format : str, default '.dbf'
        Extension of the tables when ``tables`` is a folder.
    """
    
    import os
    from glass.pys.oss import lst_ff
    from glass.tbl.col import add_fields
    
    if os.path.isdir(tables):
        __tables = lst_ff(tables, file_format=table_format)
    
    else:
        __tables = [tables]
    
    for table in __tables:
        add_fields(table, {new_field: 'varchar(50)'})
        
        name_tbl = os.path.splitext(os.path.basename(table))[0]
        name_tbl = name_tbl.lower() if name_tbl.isupper() else name_tbl
        update_cols(
            table, {new_field: name_tbl}
        )


"""
Geom in Dataframes to columns
"""

def pointxy_to_cols(df: gpd.GeoDataFrame, geomCol: str = "geometry", colX: str = "x", colY: str = "y") -> gpd.GeoDataFrame:
    """
    Write the X and Y coordinates of point geometries to columns.

    Parameters
    ----------
    df : geopandas.GeoDataFrame
        Point data (changed in place).
    geomCol : str, default "geometry"
        Geometry column.
    colX : str, default "x"
        X column.
    colY : str, default "y"
        Y column.

    Returns
    -------
    geopandas.GeoDataFrame
        ``df``.
    """
    
    df[colX] = df[geomCol].x.astype(float)
    df[colY] = df[geomCol].y.astype(float)
    
    return df


def geom_endpoints_to_cols(df: gpd.GeoDataFrame, geomCol: str = "geometry") -> gpd.GeoDataFrame:
    """
    Write the coordinates of the first and last vertex of line geometries to
    ``start_x``, ``start_y``, ``end_x``, ``end_y``.

    Parameters
    ----------
    df : geopandas.GeoDataFrame
        Line data.
    geomCol : str, default "geometry"
        Geometry column.

    Returns
    -------
    geopandas.GeoDataFrame
        New GeoDataFrame with the four columns.
    """
    
    def get_endpoints(row):
        coords = list(row[geomCol].coords)
        
        row["start_x"] = coords[0][0]
        row["start_y"] = coords[0][1]
        row["end_x"]   = coords[-1][0]
        row["end_y"]   = coords[-1][1]
        
        return row
    
    newDf = df.apply(lambda x: get_endpoints(x), axis=1)
    
    return newDf

