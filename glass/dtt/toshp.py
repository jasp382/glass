"""
Something to Shapefile
"""

from __future__ import annotations

from osgeo import ogr

from glass.prop.df import drv_name
from glass.pys.oss import fprop


def coords_to_boundshp(topLeft: tuple[float, float] | list[tuple[float, float]],
                       lowerRight: tuple[float, float] | list[tuple[float, float]], epsg: int, outshp: str,
                       outEpsg: int | None = None, fields: dict | list[dict] | None = None) -> str:
    """
    Write rectangles defined by top-left and lower-right corners to a polygon
    file.

    Parameters
    ----------
    topLeft : tuple or list of tuple
        Top-left corner(s).
    lowerRight : tuple or list of tuple
        Lower-right corner(s).
    epsg : int
        EPSG code of the coordinates.
    outshp : str
        Output file.
    outEpsg : int, optional
        Output EPSG code.
    fields : dict or list of dict, optional
        Attributes of each rectangle (string fields).

    Returns
    -------
    str
        ``outshp``.

    Raises
    ------
    ValueError
        If the corner lists have different lengths.
    """
    
    from glass.prop.prj import sref_from_epsg
    from glass.pys      import obj_to_lst
    from glass.gp.cnv   import coords_to_boundary

    toplefts = obj_to_lst(topLeft)
    lrights  = obj_to_lst(lowerRight)

    if len(toplefts) != len(lrights):
        raise ValueError(
            'topLeft and lowerRight must have the same length'
        )
    
    # Get fields to create
    if fields:
        fields = obj_to_lst(fields)
        allcols = []
        for a in fields:
            for k in a:
                if k not in allcols:
                    allcols.append(k)
    else:
        allcols=None
    
    # Create outShapefile if a path is given
    shp = ogr.GetDriverByName(
        drv_name(outshp)).CreateDataSource(outshp)
    
    SRS_OBJ = sref_from_epsg(epsg) if not outEpsg else \
        sref_from_epsg(outEpsg)
    
    lyr = shp.CreateLayer(fprop(
        outshp, 'fn'), SRS_OBJ, geom_type=ogr.wkbPolygon
    )

    # Create fields
    if fields:
        for f in allcols:
            lyr.CreateField(ogr.FieldDefn(f, ogr.OFTString))

    outDefn = lyr.GetLayerDefn()

    for i in range(len(toplefts)):
        # Get boundary geometry
        polygon = coords_to_boundary(
            toplefts[i], lrights[i],
            epsg, outEpsg=outEpsg
        )
    
        feat = ogr.Feature(outDefn)
    
        feat.SetGeometry(polygon)
        if fields:
            for d in fields:
                ks = list(d.keys())
                for c in allcols:
                    if c not in ks:
                        feat.SetField(c, '')
                    else:
                        feat.SetField(c, d[c])

        lyr.CreateFeature(feat)
    
        feat.Destroy()
    shp.Destroy()
    
    return outshp


def rstext_to_shp(inRst: str, outShp: str, epsg: int | None = None) -> str:
    """
    Write the extent of a raster as a polygon file.

    Parameters
    ----------
    inRst : str
        Raster.
    outShp : str
        Output file.
    epsg : int, optional
        EPSG code (that of the raster by default).

    Returns
    -------
    str
        ``outShp``.
    """
    
    from glass.prop.rst import rst_ext
    
    # Get Raster Extent
    left, right, bottom, top = rst_ext(inRst)
    
    # Get EPSG
    if not epsg:
        from glass.prop.prj import rst_epsg
        
        epsg = rst_epsg(inRst)
    
    # Create Boundary
    return coords_to_boundshp((left, top), (right, bottom), epsg, outShp)


"""
Extent to Shape
"""


def shpext_to_boundshp(inShp: str, outShp: str, epsg: int | None = None) -> str:
    """
    Write the extent of a vector file as a polygon file.

    Parameters
    ----------
    inShp : str
        Vector file.
    outShp : str
        Output file.
    epsg : int, optional
        EPSG code of the output (that of the input by default).

    Returns
    -------
    str
        ``outShp``.
    """

    from glass.dtt.tog import shpext_to_boundary
    
    # Get SRS for the output
    if not epsg:
        from glass.prop.prj import shp_sref
        
        srs = shp_sref(inShp)
    
    else:
        from glass.prop.prj import sref_from_epsg
        
        srs= sref_from_epsg(epsg)
    
    # Write new file
    shp = ogr.GetDriverByName(
        drv_name(outShp)).CreateDataSource(outShp)
    
    lyr = shp.CreateLayer(
        fprop(outShp, 'fn', forceLower=True),
        srs, geom_type=ogr.wkbPolygon
    )
    
    outDefn = lyr.GetLayerDefn()
    
    feat = ogr.Feature(outDefn)
    polygon = shpext_to_boundary(inShp)
    
    feat.SetGeometry(polygon)
    lyr.CreateFeature(feat)
    
    feat.Destroy()
    shp.Destroy()
    
    return outShp


def featext_to_shp(shp: str, oshp: str, epsg: int | None = None) -> str:
    """
    Replace each feature geometry by its bounding box.

    Parameters
    ----------
    shp : str
        Input file.
    oshp : str
        Output file.
    epsg : int, optional
        EPSG code (that of the input by default).

    Returns
    -------
    str
        ``oshp``.
    """

    from shapely.geometry import Polygon
    from geopandas import GeoDataFrame as gdf
    
    from glass.rd.shp   import shp_to_obj
    from glass.wt.shp   import df_to_shp
    from glass.prop.prj import shp_epsg
    from glass.prop.ext import featext_to_dfcols

    idf = shp_to_obj(shp)

    epsg = shp_epsg(shp) if not epsg else epsg

    idf = featext_to_dfcols(idf, "geometry")

    # Get new geometries
    geoms = [Polygon([
        [ext[0], ext[3]], [ext[1], ext[3]],
        [ext[1], ext[2]], [ext[0], ext[2]],
        [ext[0], ext[3]]
    ]) for ext in zip(idf.minx, idf.maxx, idf.miny, idf.maxy)]

    # Delete columns
    dropCols = ['minx', 'miny', 'maxx', 'maxy', "geometry"]
    idf.drop(dropCols, axis=1, inplace=True)

    rdf = gdf(idf, crs=f"EPSG:{str(epsg)}", geometry=geoms)

    of = df_to_shp(rdf, oshp)

    return of

