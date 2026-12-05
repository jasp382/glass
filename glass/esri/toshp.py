"""
Something to Feature Class using ArcGIS tools
"""

from __future__ import annotations

import arcpy

"""
Array to Feature Class
"""
def geomArray_to_fc(array: list[dict], output: str, GEOM_TYPE: str, EPSG: int, overwrite: bool = True, fields: dict | None = None) -> str:
    """
    Create a feature class from a list of dicts with coordinates (``GEOM``) and
    attributes.

    Parameters
    ----------
    array : list of dict
        Records with ``'GEOM': [(x, y), ...]`` and other fields.
    output : str
        Output feature class.
    GEOM_TYPE : str
        ``'POINT'``, ``'POLYLINE'`` or ``'POLYGON'``.
    EPSG : int
        EPSG code.
    overwrite : bool, default True
        Overwrite outputs.
    fields : dict, optional
        Field -> [type, length].

    Returns
    -------
    str
        ``output``.

    Raises
    ------
    ValueError
        If the geometry type is invalid.
    """
    
    from glass.esri.dp.featcls import create_feat_class
    from glass.esri.rd.shp     import shp_to_lyr
    from glass.esri.tbl.col    import add_col
    
    if overwrite: arcpy.env.overwriteOutput = True
    
    # Create a new Feature Class
    output = create_feat_class(output, GEOM_TYPE, EPSG)
    
    outLyr = shp_to_lyr(output)
    
    # Create fields
    if fields:
        if type(fields) != dict:
            raise ValueError(
                'FIELDS should be a dict'
            )
        
        else:
            for fld in fields:
                add_col(
                    outLyr, fld, fields[fld][0],
                    fields[fld][1]
                )
    
    # Add things to the feature class
    cursor = arcpy.InsertCursor(outLyr)
    point = arcpy.CreateObject("Point")
    for line in array:
        vector = arcpy.CreateObject("Array")
        
        c = 0
        for pnt in line["GEOM"]:
            point.ID = c
            point.X = pnt[0]
            point.Y = pnt[1]
            vector.add(point)
            c += 1
        
        new_row = cursor.newRow()
        new_row.Shape = vector
        
        # Add field values
        if fields:
            for fld in fields:
                if fld in line:
                    new_row.setValue(fld, line[fld])
        
        cursor.insertRow(new_row)
        
        vector = 0
    
    return output


"""
Files to Feature Class
"""

def kml_to_geodatabase(inKml: str, outLocation: str, nameGeoDb: str) -> None:
    """
    Convert a KML to a file geodatabase (``KMLToLayer``).

    Parameters
    ----------
    inKml : str
        KML file.
    outLocation : str
        Output folder.
    nameGeoDb : str
        Geodatabase name.
    """
    
    arcpy.KMLToLayer_conversion(inKml, outLocation,nameGeoDb)


def osm_to_featurecls(osmXml: str, outGeoDatabase: str) -> tuple[str, str, dict[str, str]]:
    """
    Load an OSM XML file into feature classes (ArcGIS Editor for OSM toolbox).

    Parameters
    ----------
    osmXml : str
        OSM file.
    outGeoDatabase : str
        Output geodatabase.

    Returns
    -------
    tuple
        (geodatabase, base name, {POINTS, LINES, POLYGONS} feature classes).
    """
    
    import os
    from glass.pys.oss   import fprop
    from glass.esri.wenv import create_geodb
    
    PATH_TO_OSMTBX = r''
    
    arcpy.ImportToolbox(PATH_TO_OSMTBX)
    
    geodb = create_geodb(
        os.path.dirname(outGeoDatabase), fprop(outGeoDatabase, 'fn')
    )
    
    base_name = fprop(osmXml, 'fn')
    featDataset = os.path.join(outGeoDatabase, base_name)
    
    arcpy.OSMGPFileLoader_osmtools(
        osmXml, "CONSERVE_MEMORY", "ALL",
        featDataset, os.path.join(featDataset, 'osm_pnts'),
        os.path.join(featDataset, 'osm_lnhs'),
        os.path.join(featDataset, 'osm_poly')
    )
    
    return outGeoDatabase, base_name, {
        "POINTS"   : base_name + '_osm_pt',
        "LINES"    : base_name + '_osm_ln',
        "POLYGONS" : base_name + 'osm_ply'
    }


def txt_to_pnt(inTxt: str, pntShp: str, srs: int) -> str:
    """
    Create a point feature class from a text file with coordinates.

    Parameters
    ----------
    inTxt : str
        Text file (one ``x y`` per line).
    pntShp : str
        Output feature class.
    srs : int
        EPSG code.

    Returns
    -------
    str
        ``pntShp``.
    """
    
    from glass.esri.prop.prj import get_wkt_esri
    from glass.esri.dp.featcls import create_feat_class
    
    # Create new feature class
    create_feat_class(
        pntShp, "POINT", get_wkt_esri(srs)
    )
    
    with open(inTxt, mode='r') as txt:
        cursor = arcpy.InsertCursor(pntShp)
        
        lines = txt.readlines()
        
        for line in lines:
            pnt = arcpy.CreateObject("Point")
            
            vals = line.split(" ")
            
            pnt.ID, pnt.X, pnt.Y = vals
            
            new_row = cursor.newRow()
            new_row.Shape = pnt
            cursor.insertRow(new_row)
        
        txt.close()
    
    return pntShp


"""
From Raster to Feature Class
"""
def rst_to_pnt(inRst: str, pntShp: str, rstField: str | None = None) -> str:
    """
    Raster cells to points (``RasterToPoint``).

    Parameters
    ----------
    inRst : str
        Raster.
    pntShp : str
        Output feature class.
    rstField : str, optional
        Raster field (``'Value'``).

    Returns
    -------
    str
        ``pntShp``.
    """
    
    rstField = 'Value' if not rstField else rstField
    
    arcpy.RasterToPoint_conversion(
        in_raster=inRst, out_point_features=pntShp,
        raster_field=rstField
    )
    
    return pntShp


def rst_to_polyg(inRst: str, outShp: str, rstColumn: str | None = None) -> str:
    """
    Raster to polygons (``RasterToPolygon``).

    Parameters
    ----------
    inRst : str
        Raster.
    outShp : str
        Output feature class.
    rstColumn : str, optional
        Raster field (``'Value'``).

    Returns
    -------
    str
        ``outShp``.
    """
    
    rstField = 'Value' if not rstColumn else rstColumn
        
    import arcpy
        
    arcpy.RasterToPolygon_conversion(
        in_raster=inRst, out_polygon_features=outShp, 
        simplify=None, 
        raster_field=rstField
    )
    
    return outShp


def rasterFolder_to_points(rstFolder: str, pntFolder: str, rst_field: str | None = None, outShpFormat: str = '.shp') -> None:
    """
    Convert every raster of a folder to points.

    Parameters
    ----------
    rstFolder : str
        Raster folder.
    pntFolder : str
        Output folder.
    rst_field : str, optional
        Raster field.
    outShpFormat : str, default '.shp'
        Output extension.
    """
    
    import os
    
    arcpy.env.workspace = rstFolder
    
    lst_rst = arcpy.ListRasters()
    
    outShpFormat = outShpFormat if outShpFormat[0] == '.' else \
        '.' + outShpFormat
    
    for rst in lst_rst:
        rst_to_point(
            rst, os.path.join(
                pntFld,
                os.path.splitext(os.path.basename(rst))[0] + outShpFormat
            ), rstField=rst_field
        )


"""
Geodatabase to Single File
"""

def gdb_to_shp(workspace: str, outworkspace: str) -> None:
    """
    Export every feature class of every file geodatabase in a folder to
    shapefiles.

    Parameters
    ----------
    workspace : str
        Folder with ``.gdb``.
    outworkspace : str
        Output folder (``<gdb>_<fc>.shp``).
    """
    
    import os
    from glass.esri.it import copy_feat
    
    # List GeoDatabases
    lst_gdb = arcpy.ListWorkspaces(workspace_type="FileGDB")
    
    dic_gdb = {}
    
    for gdb in lst_gdb:
        arcpy.env.workspace = gdb
        
        dic_gdb[gdb] = {}
        
        dts = arcpy.ListDatasets()
        
        for dt in dts:
            dic_gdb[gdb][dt] = arcpy.ListFeatureClasses(feature_dataset=dt)
    
    for gdb in dic_gdb:
        for dt in dic_gdb[gdb]:
            for fc in dic_gdb[gdb][dt]:
                copy_feat(
                    os.path.join(gdb, dt, fc),
                    os.path.join(
                        outworkspace,
                        f"{os.path.splitext(os.path.basename(gdb))[0]}_{fc}.shp"
                    )
                )

