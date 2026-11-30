"""
Data Management Tools > Manage Spatial Reference Systems
"""

from __future__ import annotations

import os
from osgeo import osr

from glass.pys import execmd
from glass.prop.df import drv_name
from glass.pys.oss import fprop


def def_prj(shp: str, epsg: int | str | None = None, api: str = 'ogr') -> str | int:
    """
    Create or replace the ``.prj`` file of a Shapefile.

    Parameters
    ----------
    shp : str
        Shapefile.
    epsg : int or str, optional
        EPSG code, or (``'ogr'`` only) a Shapefile whose ``.prj`` is copied.
    api : str, default 'ogr'
        ``'ogr'`` (written with OSR in ESRI WKT) or ``'epsg.io'`` (downloaded from epsg.io).

    Returns
    -------
    str or int
        Path of the ``.prj`` file, or 0 if the template ``.prj`` does not exist.

    Raises
    ------
    ValueError
        With ``'epsg.io'`` and no ``epsg``.
    """

    import shutil

    prj_file = os.path.join(
        os.path.dirname(shp),
        f'{fprop(shp, "fn")}.prj'
    )

    if api == 'ogr':
        if epsg and type(epsg) == int:
            s = osr.SpatialReference()
            s.ImportFromEPSG(int(epsg))
            s.MorphToESRI()
            prj = open(prj_file, 'w')
            prj.write(s.ExportToWkt())
            prj.close()
            return prj_file
    
        elif epsg and type(epsg) == str:
            prj_template = f'{fprop(epsg, "fn")}.prj'
        
            if not os.path.exists(prj_template):
                return 0
        
            try:
                os.remove(prj_file)
                shutil.copyfile(prj_template, prj_file)
            except:
                shutil.copyfile(prj_template, prj_file)
    
    elif api == 'epsg.io':
        if not epsg:
            raise ValueError((
                "TO use epsgio option, epsg parameter must be given"
            ))
        
        from glass.pys.web import get_file
        from glass.pys.oss import del_file

        url = f'https://epsg.io/{str(epsg)}.wkt?download'

        if os.path.exists(prj_file):
            # Delete file
            del_file(prj_file)
        
        # Get new prj
        get_file(url, prj_file)
        
    return prj_file


def proj(inShp: str | dict, outShp: str, outEPSG: int, inEPSG: int | None = None,
         api: str = 'ogr', sql: str | None = None, db_name: str | None = None,
         ilyr: str | None = None, olyr: str | None = None) -> str:
    """
    Reproject vector data into a new file or table.

    Parameters
    ----------
    inShp : str or dict
        Input file. With ``'ogr2ogr_SQLITE'``, a dict ``{'DB': sqlite_file,
        'TABLE': table}``.
    outShp : str
        Output file (table name with ``'ogr2ogr_SQLITE'``).
    outEPSG : int
        Target EPSG code.
    inEPSG : int, optional
        Source EPSG code; read from the file if omitted (required for
        ``ogr2ogr_SQLITE``).
    api : str, default 'ogr'
        ``'ogr'``, ``'ogr2ogr'``, ``'ogr2ogr_SQLITE'``, ``'pandas'`` or ``'psql'`` (through a PostGIS database).
    sql : str, optional
        ogr2ogr only: SQLite query applied to the input.
    db_name : str, optional
        ``'psql'`` only: database to use (created from the output name if omitted).
    ilyr : str, optional
        ``'ogr2ogr'`` only: input layer.
    olyr : str, optional
        ``'ogr2ogr'`` only: output layer (GeoPackages are updated).

    Returns
    -------
    str
        Output file or table.

    Raises
    ------
    ValueError
        If ``api`` is not available or the input SRS is unknown.
    """
    
    if api == 'ogr':
        """
        Using ogr Python API
        """
        
        from osgeo          import ogr
        from glass.tbl.lyr  import copy_flds
        from glass.prop.shp import get_gtype
        from glass.prop.prj import sref_from_epsg, trans_param, shp_sref
        
        def copyShp(out, outDefn, lyr_in, trans):
            for f in lyr_in:
                g = f.GetGeometryRef()
                g.Transform(trans)
                new = ogr.Feature(outDefn)
                new.SetGeometry(g)
                for i in range(0, outDefn.GetFieldCount()):
                    new.SetField(outDefn.GetFieldDefn(i).GetNameRef(), f.GetField(i))
                out.CreateFeature(new)
                new.Destroy()
                f.Destroy()
        
        # ####### #
        # Project #
        # ####### #
        inData = ogr.GetDriverByName(
            drv_name(inShp)).Open(inShp, 0)
        
        inLyr = inData.GetLayer()

        in_epsg = inEPSG if inEPSG else shp_sref(inLyr)

        transP = trans_param(in_epsg, outEPSG)

        out = ogr.GetDriverByName(
            drv_name(outShp)).CreateDataSource(outShp)
        
        outlyr = out.CreateLayer(
            fprop(outShp, 'fn'), sref_from_epsg(outEPSG),
            geom_type=get_gtype(
                inShp, name=None, py_cls=True, gisApi='ogr'
            )
        )
        
        # Copy fields to the output
        copy_flds(inLyr, outlyr)
        # Copy/transform features from the input to the output
        outlyrDefn = outlyr.GetLayerDefn()
        copyShp(outlyr, outlyrDefn, inLyr, transP)
        
        inData.Destroy()
        out.Destroy()
    
    elif api == 'ogr2ogr':
        """
        Transform SRS of any OGR Compilant Data. Save the transformed data
        in a new file
        """

        if not inEPSG:
            from glass.prop.prj import shp_epsg
            inEPSG = shp_epsg(inShp)
        
        if not inEPSG:
            raise ValueError('To use ogr2ogr, you must specify inEPSG')

        drv = drv_name(outShp)

        up = "" if drv != 'GPKG' else f" -update -append" \
            if os.path.exists(outShp) else ""
        
        otbl = olyr if olyr else fprop(outShp, 'fn')

        if not sql and not ilyr:
            _sql = ''
        elif not sql and ilyr:
            _sql = f' -dialect sqlite -sql "SELECT * FROM {ilyr}"'
        else:
            _sql = f' -dialect sqlite -sql "{sql}"'
        
        ocmd = execmd((
            f'ogr2ogr{up} -f "{drv}" {outShp} -nln "{otbl}" '
            f'{inShp}{_sql} '
            f'-s_srs EPSG:{str(inEPSG)} '
            f'-t_srs EPSG:{str(outEPSG)}'
        ))
    
    elif api == 'ogr2ogr_SQLITE':
        """
        Transform SRS of a SQLITE DB table. Save the transformed data in a
        new table
        """
        
        if not inEPSG:
            raise ValueError((
                'With ogr2ogr_SQLITE, the definition of inEPSG is '
                'demandatory.'
            ))
        
        # TODO: Verify if database is sqlite
        
        db, tbl = inShp['DB'], inShp['TABLE']
        sql = f'SELECT * FROM {tbl}' if not sql else sql
        
        outcmd = execmd((
            f'ogr2ogr -update -append -f "SQLite" {db} -nln "{outShp}" '
            f'-dialect sqlite -sql "{_sql}" -s_srs EPSG:{str(inEPSG)} '
            f'-t_srs EPSG:{str(outEPSG)} {db}'
        ))
    
    elif api == 'pandas':
        # Test if input Shp is GeoDataframe
        from glass.rd.shp import shp_to_obj
        from glass.wt.shp import df_to_shp

        df = shp_to_obj(inShp)
        
        # Project df
        newDf = df.to_crs(f'EPSG:{outEPSG}')
        
        # Save as file 
        return df_to_shp(df, outShp)
    
    elif api == 'psql':
        from glass.sql.db  import create_pgdb
        from glass.it.db   import shp_to_psql
        from glass.it.shp  import dbtbl_to_shp
        from glass.prj.sql import sql_proj

        # Create Database
        if not db_name:
            db_name = create_pgdb(fprop(
                outShp, 'fn', forceLower=True)
            )
        
        else:
            from glass.prop.sql import db_exists

            isDb = db_exists(db_name)

            if not isDb:
                create_pgdb(db_name)

        # Import Data
        inTbl = shp_to_psql(db_name, inShp, api='ogr2ogr')

        # Transform
        oTbl = sql_proj(
            db_name, inTbl, fprop(outShp, 'fn', forceLower=True),
            outEPSG, geomCol='geom', newGeom='geom'
        )

        # Export
        outShp = dbtbl_to_shp(
            db_name, oTbl, 'geom', outShp, api='psql', epsg=outEPSG
        )
    
    else:
        raise ValueError(f'Sorry, API {api} is not available')
    
    return outShp


"""
Manage spatial reference systems of any raster dataset
"""

def set_proj(rst: str, epsg: int) -> None:
    """
    Assign an SRS to a raster without changing its cells.

    Parameters
    ----------
    rst : str
        Raster file (opened in update mode).
    epsg : int
        EPSG code.
    """
    
    from osgeo import gdal
    
    img = gdal.Open(rst, 1)
    
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(epsg)
    
    img.SetProjection(srs.ExportToWkt())
    
    img.FlushCache()


def reprj_rst(inRst: str, outRst: str, inEPSG: int, outEPSG: int) -> str:
    """
    Reproject a raster with ``gdalwarp``.

    Parameters
    ----------
    inRst : str
        Input raster.
    outRst : str
        Output raster (overwritten).
    inEPSG : int
        Source EPSG code.
    outEPSG : int
        Target EPSG code.

    Returns
    -------
    str
        ``outRst``.
    """
    
    ocmd = execmd((
        f'gdalwarp -overwrite {inRst} {outRst} '
        f'-s_srs EPSG:{inEPSG} '
        f'-t_srs EPSG:{outEPSG}'
    ))
    
    return outRst

