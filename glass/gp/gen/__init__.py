"""
Tools for Geometric Generalization
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd


import os
from glass.prop.df import drv_name


def df_dissolve(df: gpd.GeoDataFrame, field: str) -> gpd.GeoDataFrame:
    """
    Dissolve a GeoDataFrame by a column.

    Parameters
    ----------
    df : geopandas.GeoDataFrame
        Data.
    field : str
        Column.

    Returns
    -------
    geopandas.GeoDataFrame
        Dissolved data.
    """

    dissDf = df.dissolve(by=field)

    return dissDf


def dissolve(inShp: str, outShp: str, fld: str, statistics: dict | None = None, api: str = 'ogr',
             ilyrname: str | None = None, olyrname: str | None = None) -> str:
    """
    Dissolve features by a column.

    Parameters
    ----------
    inShp : str
        Input file or GRASS vector.
    outShp : str
        Output file or GRASS vector.
    fld : str or list of str
        Column(s) to dissolve by.
    statistics : dict, optional
        Column -> statistic (``ogr``: SQL aggregate, e.g. ``{'area': 'SUM'}``).
    api : str, default 'ogr'
        ``'ogr'``, ``'qgis'``, ``'saga'``, ``'pygrass'``, ``'grass'`` or
        ``'pandas'``.
    ilyrname : str, optional
        Input layer.
    olyrname : str, optional
        Output layer.

    Returns
    -------
    str
        ``outShp``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """

    from glass.pys import obj_to_lst
    
    if api == 'qgis':
        import processing
        
        processing.runalg("qgis:dissolve", inShp, False, fld, outShp)
    
    elif api == 'saga':
        """
        Dissolve vectorial data by field
    
        This algorithm doesn't allow self intersections
        """
        
        from glass.pys      import execmd
        from glass.prop.shp import get_gtype

        gt = get_gtype(inShp, gisApi='pandas')

        ilines = True if gt == 'LineString' or gt == 'MultiLineString' \
            else None
        
        cmd = (
            f'saga_cmd shapes_polygons 5 -POLYGONS {inShp} -FIELDS {fld} '
            f'-DISSOLVED {outShp}'
        ) if not ilines else (
            f'saga_cmd shapes_lines 5 -LINES {inShp} -FIELD_1 '
            f'{fld} -DISSOLVED {outShp} -ALL 0'
        )
        
        outcmd = execmd(cmd)
    
    elif api == 'ogr':
        """
        Dissolve with OGR and sqlite sql
    
        field_statitics used to preserve numeric fields aggregating their values
        using some statistics
        field_statistics = {fld_name: SUM, fld_name: AVG}
    
        TODO: DISSOLVE WITHOUT FIELD
        """
        
        from glass.pys     import execmd
        from glass.pys.oss import fprop

        idrv, odrv = drv_name(inShp), drv_name(outShp)

        tname = ilyrname if ilyrname and idrv == 'GPKG' \
            else fprop(inShp, 'fn')
        
        up = "-update -append " if odrv == 'GPKG' and os.path.exists(outShp) \
            else ""
        
        nln = f' -nln {olyrname}' if olyrname and idrv == 'GPKG' else ""

        stat = '' if not statistics else ', ' + ','.join([
            f'{statistics[fld]}({fld}) AS {fld}' for fld in statistics
        ])

        fld = ", ".join(obj_to_lst(fld))

        q = (
            f'SELECT {fld}{stat}, ST_Union(geometry) '
            f'FROM {tname} '
            f'GROUP BY {fld}'
        )
        
        cmd = (
            f'ogr2ogr -f "{odrv}" {up}{outShp}{nln} {inShp} '
            f'-dialect sqlite -sql "{q};"'
        )
        
        # Execute command
        outcmd = execmd(cmd)
    
    elif api == 'pygrass':
        from grass.pygrass.modules import Module
        
        diss = Module(
            "v.dissolve", input=inShp, column=fld, output=outShp,
            overwrite=True, run_=False, quiet=True
        )
        
        diss()
    
    elif api == 'grass':
        from glass.pys  import execmd
        
        outCmd = execmd((
            f"v.dissolve input={inShp} "
            f"{f'column={fld} ' if fld else ''}"
            f"output={outShp} --overwrite --quiet"
        ))
    
    elif api == 'pandas':
        from glass.rd.shp import shp_to_obj
        from glass.wt.shp import df_to_shp

        gdf = shp_to_obj(inShp)

        ndf = df_dissolve(gdf, fld)

        outshp = df_to_shp(ndf, outShp)
    
    else:
        raise ValueError(f'The api {api} is not available')
    
    return outShp



def diss_adjacent(shp: str, col: str, value: object, dissolve_type: int, out: str) -> str:
    """
    Merge the polygons with ``col == value`` into an adjacent polygon (QGIS
    ``eliminateselectedpolygons``).

    Parameters
    ----------
    shp : str
        Polygon file.
    col : str
        Selection column.
    value : object
        Selection value.
    dissolve_type : int
        0 largest adjacent polygon, 1 smallest adjacent polygon, 2 largest
        common boundary.
    out : str
        Output file.

    Returns
    -------
    str
        ``out``.
    """

    from qgis import processing

    from glass.rd.shp import shp_to_qgslyr

    doptions = [0, 1, 2]

    dtype = 0 if dissolve_type not in doptions else dissolve_type

    ilyr = shp_to_qgslyr(shp)

    # Select by attributes
    sp = {
        "FIELD"    : col,
        "INPUT"    : ilyr,
        'METHOD'   : 0,
        "OPERATOR" : 5,
        "VALUE"    : value
    }

    sel_lyr = processing.run('qgis:selectbyattribute', sp)

    # Dissolve
    dp = {
        'INPUT'  : sel_lyr['OUTPUT'],
        'MODE'   : dtype,
        'OUTPUT' : out
    }

    processing.run('qgis:eliminateselectedpolygons', dp)

    return out


def remove_vertex_based_on_pairwise_dist(ishp: str, oshp: str, threshold: float = 0.5) -> str:
    """
    Remove polygon vertices closer than a threshold to the previous vertex.

    Parameters
    ----------
    ishp : str
        Polygon file.
    oshp : str
        Output file (multipolygons).
    threshold : float, default 0.5
        Minimum distance between consecutive vertices.

    Returns
    -------
    str
        ``oshp``.
    """

    from osgeo import ogr
    import math
    from glass.prop.prj import shp_sref

    # Open Input DataSource 
    # And create Output DataSource

    isrc = ogr.GetDriverByName(drv_name(ishp)).Open(ishp)
    ilyr = isrc.GetLayer()
    srs  = shp_sref(ilyr)

    osrc = ogr.GetDriverByName(
        drv_name(oshp)).CreateDataSource(oshp)
    olyr = osrc.CreateLayer(
        os.path.splitext(os.path.basename(oshp))[0],
        srs, geom_type=ogr.wkbMultiPolygon
    )

    # Copy fields from input to output
    idefn = ilyr.GetLayerDefn()

    fnames = []
    for i in range(0, idefn.GetFieldCount()):
        fdefn = idefn.GetFieldDefn(i)
        name  = fdefn.name

        olyr.CreateField(fdefn)
        fnames.append(name)
    
    # Iterate over Input Layer
    # And retrieve geometries
    for fid, feat in enumerate(ilyr):
        geom = feat.GetGeometryRef()
        gtype = geom.GetGeometryName().upper()

        if gtype == 'POLYGON':
            geoms = [geom]

        elif gtype == 'MULTIPOLYGON':
            geoms = [geom.GetGeometryRef(i) for i in range(geom.GetGeometryCount())]

        else:
            continue # ignore other types
        
        new_geom = ogr.Geometry(ogr.wkbMultiPolygon)
        for idx, poly in enumerate(geoms):
            new_poly = ogr.Geometry(ogr.wkbPolygon)
            for ringidx in range(poly.GetGeometryCount()):
                ring = poly.GetGeometryRef(ringidx)
                new_ring = ogr.Geometry(ogr.wkbLinearRing)
                coords_ring = []

                _i = 0
                for i in range(ring.GetPointCount()):
                    x, y, _ = ring.GetPoint(i)

                    if not i or i+1 == ring.GetPointCount():
                        new_ring.AddPoint(x, y)
                        coords_ring.append((x, y))
                        continue

                    # Get previous point coordinates
                    px, py = coords_ring[_i][0], coords_ring[_i][1]

                    dist = math.sqrt((px - x)**2 + (py - y)**2)
                    if dist < threshold:
                        continue

                    new_ring.AddPoint(x, y)
                    coords_ring.append((x, y))
                    _i += 1
                
                # Add ring to new polygon
                new_poly.AddGeometry(new_ring)
            
            # Add New polygon to Geometry
            new_geom.AddGeometry(new_poly)
        
        # Create new feature
        feat_defn = olyr.GetLayerDefn()
        new_feat = ogr.Feature(feat_defn)
        new_feat.SetGeometry(new_geom)

        for f in fnames:
            new_feat.SetField(f, feat.GetField(f))
        
        olyr.CreateFeature(new_feat)
    
    osrc.Destroy()

    return oshp

