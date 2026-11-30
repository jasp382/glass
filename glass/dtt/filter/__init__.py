"""
Data Extraction tools
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from osgeo import ogr



def sel_by_attr(inShp: str, sql: str, outShp: str, geomType: str = "area", lyrN: int = 1,
                api_gis: str = 'ogr', oEPSG: int | None = None, iEPSG: int | None = None) -> str:
    """
    Select features by attribute and write them to a new file or vector.

    Parameters
    ----------
    inShp : str
        Input file or GRASS vector.
    sql : str
        Full SQL query (SQLite dialect) for ``'ogr'``; a WHERE clause /
        expression for ``'grass'``, ``'pygrass'`` and ``'qgis'``.
    outShp : str
        Output file or GRASS vector.
    geomType : str, default "area"
        Feature type (GRASS).
    lyrN : int, default 1
        Layer number (GRASS).
    api_gis : str, default 'ogr'
        ``'ogr'``, ``'grass'``, ``'pygrass'`` or ``'qgis'``.
    oEPSG : int, optional
        Output EPSG (``ogr``, together with ``iEPSG``).
    iEPSG : int, optional
        Input EPSG (``ogr``).

    Returns
    -------
    str
        ``outShp``.

    Raises
    ------
    ValueError
        If ``api_gis`` is unknown.
    """
    
    if api_gis == 'ogr':
        from glass.pys     import execmd
        from glass.prop.df import drv_name
    
        drv = drv_name(outShp)

        srs = f" -s_srs EPSG:{str(iEPSG)} -t_srs EPSG:{str(oEPSG)}" \
            if oEPSG and iEPSG else ""
    
        cmd = (
            f'ogr2ogr -f "{drv}" {outShp} {inShp} -dialect sqlite '
            f'-sql "{sql}"{srs}'
        )
    
        # Execute command
        outcmd = execmd(cmd)
    
    elif api_gis == 'pygrass':
        """
        v.extract via pygrass
        """
        
        from grass.pygrass.modules import Module
        
        m = Module(
            "v.extract", input=inShp, type=geomType, layer=lyrN,
            where=sql, output=outShp, overwrite=True,
            run_=False, quiet=True
        )
        
        m()
    
    elif api_gis == 'grass':
        """
        v.extract via command shell
        """
        
        from glass.pys import execmd
        
        rcmd = execmd((
            f"v.extract input={inShp} type={geomType} layer={str(lyrN)} "
            f"where={sql} output={outShp} --overwrite --quiet"
        ))
    
    elif api_gis == 'qgis':
        """
        Use native:extractbyexpression available on QGIS
        """

        from qgis import processing

        params = {
            'INPUT'      : inShp,
            'EXPRESSION' : sql,
            'OUTPUT'     : outShp
        }

        processing.run("native:extractbyexpression", params)
    
    else:
        raise ValueError(f'API {api_gis} is not available')
    
    return outShp


def sel_by_loc(shp: str, boundary_filter: str, filtered_output: str) -> None:
    """
    Write the features of a file that intersect the first feature of another
    file (OGR spatial filter).

    Parameters
    ----------
    shp : str
        Input file.
    boundary_filter : str
        File whose first feature is the filter.
    filtered_output : str
        Output file.
    """
    
    from osgeo          import ogr
    from glass.prop.df  import drv_name
    from glass.prop.shp import get_gtype
    from glass.tbl.lyr  import copy_flds
    from glass.dtt.cp   import copy_feat
    from glass.pys.oss  import fprop
    
    # Open main data
    dtSrc = ogr.GetDriverByName(drv_name(shp)).Open(shp, 0)
    lyr = dtSrc.GetLayer()
    
    # Get filter geom
    filter_shp = ogr.GetDriverByName(
        drv_name(boundary_filter)).Open(boundary_filter, 0)
    filter_lyr = filter_shp.GetLayer()
    
    c = 0
    for f in filter_lyr:
        if c: break

        geom = f.GetGeometryRef()
        c += 1
    
    filter_shp.Destroy()
    
    # Apply filter
    lyr.SetSpatialFilter(geom)
    
    # Copy filter objects to a new shape
    out = ogr.GetDriverByName(
        drv_name(filtered_output)).CreateDataSource(filtered_output)
    
    outLyr  = out.CreateLayer(
        fprop(filtered_output, 'fn'),
        geom_type=get_gtype(shp, gisApi='ogr', name=None, py_cls=True)
    )
    
    # Copy fields
    copy_flds(lyr, outLyr)
    
    copy_feat(
        lyr, outLyr,
        outDefn=outLyr.GetLayerDefn(), only_geom=False, gisApi='ogrlyr'
    )


def geom_by_idx(inShp: str, idx: int) -> str:
    """
    Geometry of the feature at a given position, as WKT.

    Parameters
    ----------
    inShp : str
        Vector file.
    idx : int
        Feature position (0-based).

    Returns
    -------
    str
        WKT.

    Raises
    ------
    ValueError
        If there is no feature at ``idx``.
    """
    
    from osgeo         import ogr
    from glass.prop.df import drv_name
    
    src = ogr.GetDriverByName(drv_name(inShp)).Open(inShp)
    lyr = src.GetLayer()
    
    c = 0
    geom = None
    for f in lyr:
        if idx == c:
            geom = f.GetGeometryRef()
        
        else:
            c += 1
    
    if not geom:
        raise ValueError("inShp has not idx")
    
    _geom = geom.ExportToWkt()
    
    del lyr
    src.Destroy()
    
    return _geom


def get_attr_values_in_location(inShp: str, attr: str, geomFilter: ogr.Geometry | None = None,
                                shpFilter: str | None = None) -> list:
    """
    Values of an attribute for the features that intersect a geometry or the
    first feature of a file.

    Parameters
    ----------
    inShp : str
        Vector file.
    attr : str
        Attribute.
    geomFilter : osgeo.ogr.Geometry, optional
        Filter geometry.
    shpFilter : str, optional
        File whose first feature is the filter.

    Returns
    -------
    list
        Attribute values.

    Raises
    ------
    ValueError
        If no filter is given.
    """
    
    from osgeo         import ogr
    from glass.prop.df import drv_name
    
    if not geomFilter and not shpFilter:
        raise ValueError(
            'A geom object or a path to a sho file should be given'
        )
    
    if shpFilter:
        # For now the shpFilter must have only one feature
        filter_shp = ogr.GetDriverByName(
            drv_name(shpFilter)).Open(shpFilter, 0)
        
        filter_lyr = filter_shp.GetLayer()
        c= 0
        for f in filter_lyr:
            if c:
                break
            
            geom = f.GetGeometryRef()
            c += 1
        
        filter_shp.Destroy()
    
    else:
        geom = geomFilter
    
    # Open Main data
    dtSrc = ogr.GetDriverByName(drv_name(inShp)).Open(inShp, 0)
    lyr = dtSrc.GetLayer()
    
    lyr.SetSpatialFilter(geom)
    
    # Get attribute values
    ATTRIBUTE_VAL = [feat.GetField(attr) for feat in lyr]
    
    dtSrc.Destroy()
    
    return ATTRIBUTE_VAL


def split_whr_attrIsTrue(osm_fc: str, outputfolder: str, fields: str | list[str] | None = None,
                         sel_fields: list[str] | None = None, basename: str | None = None) -> None:
    """
    For each field, write the features where it is not empty to a new shapefile
    (e.g. one file per OSM key).

    Parameters
    ----------
    osm_fc : str
        Input file.
    outputfolder : str
        Output folder.
    fields : str or list of str, optional
        Fields to use (all by default).
    sel_fields : list of str, optional
        Columns to keep in every output (besides the field itself and the
        geometry).
    basename : str, optional
        Prefix of the outputs (``<basename>_<field>.shp``).
    """

    import os
    from glass.prop.shp   import lst_shpcols
    from glass.dtt.filter import sel_by_attr

    # List table fields
    tbl_fields = fields if fields else lst_shpcols(osm_fc)

    if type(tbl_fields) == str:
        tbl_fields = [tbl_fields]

    if sel_fields:
        sel_fields.append('geometry')
        aux = 1

    else:
        aux = 0

    # Export each field in data
    outFilename = '{}.shp' if not basename else basename + '_{}.shp'
    for fld in tbl_fields:
        a = 0
        if not aux:
            sel_fields = ['geometry', fld]
        else:
            if fld not in sel_fields:
                sel_fields.append(fld)
                a += 1

        sel_by_attr(
            osm_fc,
            "SELECT {flds} FROM {t} WHERE {f}<>''".format(
                f=fld, t=os.path.splitext(os.path.basename(osm_fc))[0],
                flds=', '.join(sel_fields)
                ),
            os.path.join(
                outputfolder,
                outFilename.format(fld if fld.islower() else fld.lower())
            ), api_gis='ogr'
        )

        if a:
            sel_fields.remove(fld)

