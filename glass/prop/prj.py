"""
Spatial reference system properties: EPSG codes of files and DataFrames,
OSR objects and coordinate transformations.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd


import os
from osgeo import gdal, osr, ogr


def df_epsg(df: gpd.GeoDataFrame, geom_col: str = 'geometry') -> int | None:
    """
    Return the EPSG code of a GeoDataFrame.

    Parameters
    ----------
    df : geopandas.GeoDataFrame
        Input data.
    geom_col : str, default 'geometry'
        Geometry column.

    Returns
    -------
    int or None
        EPSG code, or None if the CRS has no EPSG equivalent.
    """

    epsg = df[geom_col].crs.to_epsg()

    return epsg


def trans_param(in_epsg: int, out_epsg: int,
                export_all: bool | None = None) -> osr.CoordinateTransformation | dict:
    """
    Create an OSR coordinate transformation between two EPSG codes.

    Parameters
    ----------
    in_epsg : int
        Source EPSG code.
    out_epsg : int
        Target EPSG code.
    export_all : bool, optional
        If True, also return the two ``SpatialReference`` objects.

    Returns
    -------
    osgeo.osr.CoordinateTransformation or dict
        The transformation, or ``{'input': srs_in, 'output': srs_out,
        'transform': transformation}``.
    """
    
    i = osr.SpatialReference()
    i.ImportFromEPSG(in_epsg)
    o = osr.SpatialReference()
    o.ImportFromEPSG(out_epsg)
    t = osr.CoordinateTransformation(i, o)
    if not export_all:
        return t
    else:
        return {'input': i, 'output': o, 'transform': t}


def epsg_to_wkt(epsg: int) -> str:
    """
    Return the WKT definition of an EPSG code.

    Parameters
    ----------
    epsg : int
        EPSG code.

    Returns
    -------
    str
        WKT string.
    """
    s = osr.SpatialReference()
    s.ImportFromEPSG(epsg)
    
    return s.ExportToWkt()


def sref_from_epsg(epsg: int) -> osr.SpatialReference:
    """
    Create an OSR spatial reference from an EPSG code.

    Parameters
    ----------
    epsg : int
        EPSG code.

    Returns
    -------
    osgeo.osr.SpatialReference
        Spatial reference object.
    """
    s = osr.SpatialReference()
    s.ImportFromEPSG(epsg)
    
    return s


def shp_sref(shp: str | ogr.Layer, lyrn: str | None = None) -> osr.SpatialReference | None:
    """
    Return the spatial reference of a vector file or OGR layer.

    Parameters
    ----------
    shp : str or osgeo.ogr.Layer
        Vector file (File Geodatabases are opened with ``OpenFileGDB``) or an
        open layer.
    lyrn : str, optional
        Layer name; first layer if omitted.

    Returns
    -------
    osgeo.osr.SpatialReference or None
        Spatial reference, or None if the layer has none.
    """
    
    from glass.prop.df import drv_name
    
    if type(shp) == ogr.Layer:
        lyr = shp
        
        c = 0
    
    else:
        drv = 'OpenFileGDB' if '.gdb' in shp else drv_name(shp)

        data = ogr.GetDriverByName(drv).Open(shp, 0)
        
        lyr = data.GetLayer() if not lyrn \
            else data.GetLayer(lyrn)
        
        c = 1
    
    spref = lyr.GetSpatialRef()
    
    if c:
        del lyr
        data.Destroy()
    
    return spref


def gml_epsg(gmlFile: str) -> str | None:
    """
    Read the EPSG code of a GML file from the ``srsName`` of its first
    geometry.

    Parameters
    ----------
    gmlFile : str
        GML file.

    Returns
    -------
    str or None
        EPSG code as text (e.g. ``'3763'``), or None if not found.
    """
    
    from xml.dom import minidom
    
    geomTag = [
        'gml:Polygon', 'gml:MultiPolygon', 
        'gml:Point', 'gml:MultiPoint',
        'gml:LineString', 'gml:MultiLineString'
    ]
    
    # Open XML
    xmlDoc = minidom.parse(gmlFile)
    
    epsgValue = None
    for geom in geomTag:
        if epsgValue:
            break
        
        xmlNodes = xmlDoc.getElementsByTagName(geom)
        
        if not xmlNodes:
            continue
        
        epsgValue = xmlNodes[0].attributes["srsName"].value.split(':')[1]
    
    return epsgValue


def shp_epsg(shp: str, returnIsProj: bool | None = None,
             lyrname: str | None = None) -> int | tuple[int, bool | None]:
    """
    Return the EPSG code of a vector file.

    Parameters
    ----------
    shp : str
        Vector file (GML files are parsed directly).
    returnIsProj : bool, optional
        If True, also return whether the SRS is projected.
    lyrname : str, optional
        Layer name in multi-layer sources.

    Returns
    -------
    int or tuple
        EPSG code, or ``(epsg, True)`` / ``(epsg, None)`` with ``returnIsProj``.

    Raises
    ------
    ValueError
        If the file has no spatial reference.
    """
    
    from glass.pys.oss import fprop
    
    if fprop(shp, 'ff') != '.gml':
        proj = shp_sref(shp, lyrn=lyrname)
    else:
        epsg = gml_epsg(shp)
        
        if not epsg:
            raise ValueError(f'{shp} file has not Spatial Reference assigned!')
        
        proj = sref_from_epsg(int(epsg))
    
    if not proj:
        raise ValueError(f'{shp} file has not Spatial Reference assigned!')

    epsg = int(str(proj.GetAttrValue('AUTHORITY', 1)))
    
    if not returnIsProj:
        return epsg
    else:
        if proj.IsProjected():
            mod_proj = proj.GetAttrValue(str('projcs'))
            
            if not mod_proj:
                return epsg, None
            else:
                return epsg, True
        
        else:
            return epsg, None


"""
Raster Spatial Reference Systems
"""

def rst_epsg(rst: str, returnIsProj: bool | None = None) -> int | tuple[int, bool | None]:
    """
    Return the EPSG code of a raster file.

    Parameters
    ----------
    rst : str
        Raster file.
    returnIsProj : bool, optional
        If True, also return whether the SRS is projected.

    Returns
    -------
    int or tuple
        EPSG code, or ``(epsg, isproj)`` with ``returnIsProj``.

    Raises
    ------
    ValueError
        If the file does not exist or has no SRS.
    """
    
    from glass.prop.img import rst_epsg as repsg
    
    if not os.path.exists(rst):
        raise ValueError((
            f"{rst} does not exist! Please give a valid "
            "path to a raster file"
        ))
    
    d = gdal.Open(rst)
    
    if not returnIsProj:
        epsg = repsg(d, isproj=None)

        return epsg
    else:
        epsg, isproj = repsg(d, isproj=True)

        return epsg, isproj


"""
Generic Methods
"""

def get_epsg(inFile: str, is_proj: bool | None = None,
             lyrname: str | None = None) -> int | tuple[int, bool | None]:
    """
    Return the EPSG code of any raster or vector file.

    Parameters
    ----------
    inFile : str
        Raster or vector file. For a File Geodatabase layer, use
        ``.../data.gdb/layer`` or pass ``lyrname``.
    is_proj : bool, optional
        If True, also return whether the SRS is projected.
    lyrname : str, optional
        Layer name in multi-layer sources.

    Returns
    -------
    int or tuple
        EPSG code, or ``(epsg, isproj)`` with ``is_proj``.
    """
    
    from glass.prop.df import is_rst, is_shp

    irst, ishp = is_rst(inFile), is_shp(inFile)
    
    if irst and not ishp:
        return rst_epsg(inFile, returnIsProj=is_proj)
    
    elif not irst and ishp:
        return shp_epsg(
            inFile,
            returnIsProj=is_proj,
            lyrname=lyrname
        )
    
    else:
        # Assuming we have a geodatabase
        if inFile[-4:] != '.gdb':
            lyrname = os.path.basename(inFile)
            inFile = os.path.dirname(inFile)

            if inFile[-4:] != '.gdb':
                inFile = os.path.dirname(inFile)
            
        return shp_epsg(inFile, returnIsProj=is_proj, lyrname=lyrname)


def get_srs(in_file: str) -> osr.SpatialReference | None:
    """
    Return the spatial reference of any raster or vector file.

    Parameters
    ----------
    in_file : str
        Raster or vector file.

    Returns
    -------
    osgeo.osr.SpatialReference or None
        Spatial reference built from the file EPSG code.
    """

    epsg = get_epsg(in_file)

    return None if not epsg else sref_from_epsg(epsg)

