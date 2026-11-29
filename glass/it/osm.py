"""
Convert OpenStreetMap files (``.osm``/``.pbf``) to other vector formats.
"""

from __future__ import annotations

def osm_to_sqdb(osmXml: str, osmSQLITE: str) -> str:
    """
    Convert an OSM file to a SpatiaLite database with ``ogr2ogr``.

    Parameters
    ----------
    osmXml : str
        OSM file (``.osm`` or ``.pbf``).
    osmSQLITE : str
        Output ``.sqlite`` file.

    Returns
    -------
    str
        ``osmSQLITE``.
    """
    
    from glass.it.shp import shp_to_shp
    
    return shp_to_shp(
        osmXml, osmSQLITE, gapi='ogr', spatialite=True)


def osm_to_gpkg(osm: str, gpkg: str, oepsg: int | None = None) -> str:
    """
    Convert an OSM file to a GeoPackage with ``ogr2ogr``.

    Parameters
    ----------
    osm : str
        OSM file (``.osm`` or ``.pbf``).
    gpkg : str
        Output GeoPackage (layers ``points``, ``lines``, ``multilinestrings``,
        ``multipolygons``, ``other_relations``).
    oepsg : int, optional
        EPSG code to reproject to (input is EPSG:4326).

    Returns
    -------
    str
        ``gpkg``.
    """

    from glass.it.shp import shp_to_shp

    return shp_to_shp(osm, gpkg, oepsg=oepsg)


def osm_to_featcls(xmlOsm: str, output: str, fileFormat: str = '.shp',
                   useXmlName: bool | None = None, outepsg: int = 4326) -> str:
    """
    Convert an OSM file into one vector file per geometry type.

    Creates ``pnt``, ``lnh``, ``mlnh`` and ``poly`` files in ``output``.

    Parameters
    ----------
    xmlOsm : str
        OSM file.
    output : str
        Output folder.
    fileFormat : str, default '.shp'
        Output extension.
    useXmlName : bool, optional
        If True, prefix the outputs with the OSM file name.
    outepsg : int, default 4326
        EPSG code of the outputs.

    Returns
    -------
    str
        ``output``.
    """

    import os
    from glass.dtt.filter import sel_by_attr
    from glass.pys.oss    import fprop, del_file
    
    # Convert xml to sqliteDB
    gpkg = osm_to_gpkg(xmlOsm, os.path.join(
        output, fprop(xmlOsm, 'fn') + '.gpkg'))

    # sqliteDB to Feature Class
    TABLES = {'points' : 'pnt', 'lines' : 'lnh',
              'multilinestrings' : 'mlnh', 'multipolygons' : 'poly'}
    
    bname = "" if not useXmlName else fprop(xmlOsm, 'fn') + "_"
    fileFormat = fileFormat if fileFormat[0] == '.' else "." + fileFormat
    oepsg = None if outepsg == 4326 else outepsg
    
    for T in TABLES:
        sel_by_attr(
            gpkg, f"SELECT * FROM {T}",
            os.path.join(output, f"{bname}{TABLES[T]}{fileFormat}"),
            api_gis='ogr', oEPSG=oepsg, iEPSG=4326
        )
    
    # Del temp DB
    del_file(gpkg)

    return output


def getosm_to_featcls(inBoundary: str, outVector: str, boundaryEpsg: int = 4326,
                         vectorFormat: str = '.shp') -> str:
    """
    Download OSM data for an area and convert it to vector files.

    Parameters
    ----------
    inBoundary : str
        File with the area of interest.
    outVector : str
        Output folder (see :func:`osm_to_featcls`).
    boundaryEpsg : int, default 4326
        EPSG code of ``inBoundary``.
    vectorFormat : str, default '.shp'
        Output extension.

    Returns
    -------
    str
        Output folder.
    """

    import os
    from glass.acq.osm.dwl import download_by_boundary

    # Download data from the web
    osmData = download_by_boundary(
        inBoundary, os.path.dirname(outVector), 'fresh_osm',
        boundaryEpsg, GetUrl=None
    )

    # Convert data to regular vector file
    return osm_to_featcls(
        osmData, outVector, fileFormat=vectorFormat
    )


"""
Merge OSM
"""

def osm_merge(osm_files: list[str], out_osm: str) -> str:
    """
    Merge several OSM files into one with ``osmium merge``.

    Parameters
    ----------
    osm_files : list of str
        OSM files.
    out_osm : str
        Output file.

    Returns
    -------
    str
        ``out_osm``.

    Raises
    ------
    ValueError
        If ``osm_files`` is not a non-empty list.
    """

    from glass.pys import execmd

    if type(osm_files) != list:
        raise ValueError((
            'osm_files must be a list with path to several '
            'OSM Files'
        ))
    
    if len(osm_files) == 0:
        raise ValueError((
            'osm_files must be a non empty list'
        ))

    rcmd = execmd(f"osmium merge {' '.join(osm_files)} -o {out_osm}")

    return out_osm
