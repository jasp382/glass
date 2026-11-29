"""
Vector file properties: extent, feature count, geometry type and fields.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from osgeo import ogr

    import geopandas as gpd


"""
Extent of Shapefiles and such
"""


def get_ext(shp: str, lyrname: str | None = None) -> list[float]:
    """
    Return the extent of a vector file (read with OGR).

    Parameters
    ----------
    shp : str
        Vector file or File Geodatabase.
    lyrname : str, optional
        Layer name; first layer if omitted.

    Returns
    -------
    list of float
        ``[left, right, bottom, top]``.
    """
    
    gisApi = 'ogr'
    
    if gisApi == 'ogr':
        from osgeo         import ogr
        from glass.prop.df import drv_name

        drv = 'OpenFileGDB' if '.gdb' in shp else drv_name(shp)
    
        dt = ogr.GetDriverByName(drv).Open(shp, 0)

        lyr = dt.GetLayer(lyrname) if lyrname else dt.GetLayer()
        
        extent = lyr.GetExtent()
    
        dt.Destroy()
    
    return list(extent)


def feat_count(shp: str, gisApi: str = 'pandas', layer_name: str | None = None,
               work: str | None = None, loc: str | None = None) -> int:
    """
    Count the features of a vector file or GRASS vector.

    Parameters
    ----------
    shp : str
        Vector file, or the name of a GRASS vector table with
        ``gisApi='grass'``.
    gisApi : str, default 'pandas'
        ``'pandas'`` (GeoPandas), ``'ogr'`` or ``'grass'`` (counts rows in the
        SQLite database of the GRASS location).
    layer_name : str, optional
        Layer name (``'pandas'`` only).
    work : str, optional
        GRASS GIS database folder (required with ``'grass'``).
    loc : str, optional
        GRASS location name (required with ``'grass'``).

    Returns
    -------
    int
        Number of features.

    Raises
    ------
    ValueError
        If ``gisApi`` is not supported, or ``work``/``loc`` are missing with
        ``'grass'``.
    """
    
    if gisApi == 'ogr':
        from osgeo         import ogr
        from glass.prop.df import drv_name
    
        data = ogr.GetDriverByName(drv_name(shp)).Open(shp, 0)
        lyr = data.GetLayer()
        fcnt = int(lyr.GetFeatureCount())
        data.Destroy()
    
    elif gisApi == 'grass':
        if not work or not loc:
            raise ValueError((
                "If gisApi=='grass', work and loc must be defined!"
            ))
        
        import os
        from glass.prop.sql import row_num
        
        db = os.path.join(
            work, loc, 'PERMANENT', 'sqlite', 'sqlite.db'
        )

        fcnt = row_num(db, shp, api='sqlite')
    
    elif gisApi == 'pandas':
        from glass.rd.shp import shp_to_obj
        
        gdf = shp_to_obj(shp, lyr=layer_name)
        
        fcnt = int(gdf.shape[0])
        
        del gdf
    
    else:
        raise ValueError(f'The api {gisApi} is not available')
    
    return fcnt


def featcnt_infolder(folder: str, geoformat: str = '.shp') -> int:
    """
    Count the features of all vector files of a folder.

    Parameters
    ----------
    folder : str
        Folder.
    geoformat : str, default '.shp'
        Extension of the files to read.

    Returns
    -------
    int
        Total number of features.
    """

    from glass.rd.shp import shp_to_obj
    from glass.pys.oss import lst_ff

    shps = lst_ff(folder, file_format=geoformat)

    nfeat = []
    for s in shps:
        df = shp_to_obj(s)

        nfeat.append(df.shape[0])
    
    return sum(nfeat)



def get_gtype(shp: str | gpd.GeoDataFrame, name: bool = True, py_cls: bool | None = None,
              geomCol: str = 'geometry', gisApi: str = 'pandas') -> str | int | dict | None:
    """
    Return the geometry type of a vector file or GeoDataFrame.

    Parameters
    ----------
    shp : str or geopandas.GeoDataFrame
        Vector file, or a GeoDataFrame (``'pandas'`` only).
    name : bool, default True
        ``'ogr'`` only: return the type name (e.g. ``'MULTIPOLYGON'``).
    py_cls : bool, optional
        ``'ogr'`` only: return the OGR type code (e.g. ``ogr.wkbMultiPolygon``).
        With ``name`` too, returns ``{name: code}``.
    geomCol : str, default 'geometry'
        Geometry column of a GeoDataFrame.
    gisApi : str, default 'pandas'
        ``'pandas'`` (returns GeoPandas names such as ``'MultiPolygon'``) or
        ``'ogr'``.

    Returns
    -------
    str, int, dict or None
        Geometry type, as described above.

    Raises
    ------
    ValueError
        If ``gisApi`` is not supported.
    """
    
    if gisApi == 'pandas':
        from glass.prop.gpd import geom_type
        from pandas import DataFrame
        
        if not isinstance(shp, DataFrame):
            from glass.rd.shp import shp_to_obj
            
            gdf     = shp_to_obj(shp)
            geomCol = "geometry"
        
        else:
            gdf = shp
        
        return geom_type(gdf, geomCol)
    
    elif gisApi == 'ogr':
        from osgeo      import ogr
        from glass.prop.df import drv_name
        
        geom_types = {
            "POINT"           : ogr.wkbPoint,
            "MULTIPOINT"      : ogr.wkbMultiPoint,
            "LINESTRING"      : ogr.wkbLineString,
            "MULTILINESTRING" : ogr.wkbMultiLineString,
            "POLYGON"         : ogr.wkbPolygon,
            "MULTIPOLYGON"    : ogr.wkbMultiPolygon
        }
        
        d = ogr.GetDriverByName(drv_name(shp)).Open(shp, 0)
        l = d.GetLayer()
        gtype = l.GetGeomType()

        for g in geom_types:
            if gtype == geom_types[g]:
                gname = g; gcls = geom_types[g]
                break
        
        d.Destroy()
        del l
        
        return {gname: gcls} if name and py_cls else gname \
                if name and not py_cls else gcls \
                if not name and py_cls else None
    
    else:
        raise ValueError(f'The api {gisApi} is not available')


"""
Fields Information
"""

def lst_shpcols(shp: str | ogr.Layer) -> list[str]:
    """
    List the attribute fields of a vector file or OGR layer.

    Parameters
    ----------
    shp : str or osgeo.ogr.Layer
        Vector file (first layer) or an open layer.

    Returns
    -------
    list of str
        Field names (geometry not included).
    """
    
    from osgeo         import ogr
    from glass.prop.df import drv_name
    
    if type(shp) == ogr.Layer:
        lyr = shp
        c=0
    
    else:
        data = ogr.GetDriverByName(
            drv_name(shp)).Open(shp, 0)
    
        lyr = data.GetLayer()
        c= 1
    
    defn = lyr.GetLayerDefn()
    
    fields = []
    for i in range(0, defn.GetFieldCount()):
        fdefn = defn.GetFieldDefn(i)
        fields.append(fdefn.name)
    
    if c:
        del lyr
        data.Destroy()
    
    return fields

