"""
File format properties: supported extensions, GDAL/OGR and GRASS driver
names and layers of multi-layer sources.
"""

from __future__ import annotations


def vector_formats() -> list[str]:
    """
    Return the extensions treated as vector formats.

    Returns
    -------
    list of str
        Extensions with the dot (e.g. ``'.shp'``, ``'.gml'``, ``'.gdb'``).
    """
    return [
        '.shp', '.gml', '.json', '.geojson', '.kml',
        '.osm', '.pbf', '.dbf', '.vct', '.nc', '.vrt',
        '.sqlite', '.gdb'
    ]


def raster_formats() -> list[str]:
    """
    Return the extensions treated as raster formats.

    Returns
    -------
    list of str
        Extensions (e.g. ``'.tif'``, ``'.img'``, ``'.jp2'``).
    """
    return [
        '.tiff', '.tif', '.img', '.nc', '.ecw', '.jpg', 
        '.png', '.vrt', '.jp2', '.asc'
    ]


def is_rst(_file: str) -> bool | None:
    """
    Check whether a path has a raster extension.

    Parameters
    ----------
    _file : str
        File path.

    Returns
    -------
    bool or None
        True if the extension is in :func:`raster_formats`, None otherwise.
    """
    from glass.pys.oss import fprop

    rst_lst = raster_formats()
    
    file_ext = fprop(_file, 'ff')
    
    if file_ext not in rst_lst:
        return None
    else:
        return True


def is_shp(_file: str) -> bool | None:
    """
    Check whether a path has a vector extension.

    Parameters
    ----------
    _file : str
        File path.

    Returns
    -------
    bool or None
        True if the extension is in :func:`vector_formats`, None otherwise.
    """
    from glass.pys.oss import fprop
    
    lst = vector_formats()
    
    file_ext = fprop(_file, 'ff')
    
    if file_ext not in lst:
        return None
    else:
        return True


"""
GDAL Drivers Name
"""

def drv_name(_file: str) -> str:
    """
    Return the GDAL/OGR driver name for a file, based on its extension.

    Parameters
    ----------
    _file : str
        File path.

    Returns
    -------
    str
        Driver name, e.g. ``'GTiff'`` for ``.tif``, ``'ESRI Shapefile'`` for
        ``.shp``, ``'GPKG'`` for ``.gpkg``.

    Raises
    ------
    KeyError
        If the extension is not mapped.
    """
    
    import os
    
    drv = {
        # Vector files
        '.gml'    : 'GML',
        '.shp'    : 'ESRI Shapefile',
        '.json'   : 'GeoJSON',
        '.kml'    : 'KML',
        '.osm'    : 'OSM',
        '.dbf'    : 'ESRI Shapefile',
        '.vct'    : 'Idrisi',
        '.nc'     : 'netCDF',
        '.vrt'    : 'VRT',
        '.mem'    : 'MEMORY',
        '.sqlite' : 'SQLite',
        '.gdb'    : 'FileGDB',
        # Raster files
        '.tif'    : 'GTiff',
        '.ecw'    : 'ECW',
        '.mpr'    : 'ILWIS',
        '.mpl'    : 'ILWIS',
        '.jpg'    : 'JPEG',
        '.nc'     : 'netCDF',
        '.png'    : 'PNG',
        '.vrt'    : 'VRT',
        '.asc'    : 'AAIGrid',
        '.img'    : 'HFA',
        # Vector or Raster
        '.gpkg'   : 'GPKG',
        '.xlsx'   : 'XLSX'
    }
    return str(drv[os.path.splitext(_file)[1]])


"""
GRASS GIS Drivers
"""

def grs_shp_drv() -> dict[str, str]:
    """
    Return the GRASS GIS vector output formats by extension.

    Returns
    -------
    dict of {str: str}
        Extension -> format name for ``v.out.ogr``.
    """
    return {
        '.shp'  : 'ESRI_Shapefile',
        '.gml'  : 'GML',
        '.gpkg' : 'GPKG'
    }


def grs_rst_drv() -> dict[str, str]:
    """
    Return the GRASS GIS raster output formats by extension.

    Returns
    -------
    dict of {str: str}
        Extension -> format name for ``r.out.gdal``.
    """
    return {
        '.tif'  : 'GTiff',
        '.img'  : 'HFA',
        '.gpkg' : 'GPKG'
    }



"""
Layers Properties
"""

def lst_layers(src: str) -> list[str]:
    """
    List the layers of a multi-layer source (GeoPackage, File Geodatabase).

    Parameters
    ----------
    src : str
        Path to the data source.

    Returns
    -------
    list of str
        Layer names (read with ``fiona.listlayers``).
    """

    import fiona

    layers = fiona.listlayers(src)

    return layers

