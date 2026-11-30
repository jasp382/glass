"""
Tools for sampling
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd
    import pandas as pd
    from osgeo import ogr
    from shapely.geometry import Polygon

import random

from glass.pys import execmd

"""
Random Points
"""

def get_random_points_inside_polygon(npnt: int, poly: Polygon, epsg: int, bounds: tuple | None = None) -> gpd.GeoDataFrame:
    """
    Random points inside a polygon (rejection sampling in its bounds).

    Parameters
    ----------
    npnt : int
        Number of points.
    poly : shapely.geometry.Polygon
        Polygon.
    epsg : int
        EPSG code.
    bounds : tuple, optional
        (left, bottom, right, top) to sample in (polygon bounds by default).

    Returns
    -------
    geopandas.GeoDataFrame
        Points.
    """

    import random         as rdn
    import geopandas      as gp
    from shapely.geometry import Point

    pnts = []

    # Get bounds
    left, bottom, right, top = list(poly.bounds) if not bounds \
        else bounds
    
    # Get Ranges
    xrng = right - left
    yrng = top - bottom

    while len(pnts) < npnt:
        # generate a random x and y for each point
        x = left + rdn.random() * xrng
        y = bottom + rdn.random() * yrng

        p = Point(x, y)

        if poly.contains(p):
            pnts.append(p)
    
    gdf = gp.GeoDataFrame(
        {'pid' : list(range(1, npnt + 1)), 'geom' : pnts},
        crs=f'EPSG:{str(epsg)}', geometry='geom'
    )

    return gdf


def get_randpnt_in_circle(df: gpd.GeoDataFrame, radius: float | str, geomcol: str, epsg: int, radius_is_col: bool | None = None) -> gpd.GeoDataFrame:
    """
    Move each point to a random location within a circle centred on it.

    Parameters
    ----------
    df : geopandas.GeoDataFrame
        Points.
    radius : float or str
        Radius, or a radius column with ``radius_is_col``.
    geomcol : str
        Geometry column.
    epsg : int
        EPSG code.
    radius_is_col : bool, optional
        ``radius`` is a column name.

    Returns
    -------
    geopandas.GeoDataFrame
        Data with new geometries.
    """

    import numpy as np

    from glass.it.pd import pnt_dfwxy_to_geodf
    
    # Get X | Y
    if type(geomcol) == str:
        df["fx"], df["fy"] = df[geomcol].x, df[geomcol].y
    else:
        df["fx"], df["fy"] = df[geomcol[0]], df[geomcol[1]]

    # Random angle
    df["alpha"] = 2 * np.pi * np.random.random(df.shape[0])

    # Random radius
    if radius_is_col:
        df["rradius"] = df[radius] * np.sqrt(np.random.random(df.shape[0]))
    else:
        df["rradius"] = radius * np.sqrt(np.random.random(df.shape[0]))

    # Get coordinates
    df['nx'] = df.rradius * np.cos(df["alpha"]) + df.fx
    df['ny'] = df.rradius * np.sin(df["alpha"]) + df.fy

    # Go for geometry
    dcols = ['fx', 'fy', 'alpha', 'rradius']

    if type(geomcol) == str:
        dcols.append(geomcol)
    
    df.drop(dcols, axis=1, inplace=True)

    df = pnt_dfwxy_to_geodf(df, 'nx', 'ny', epsg)
    
    return df


def get_random_point(minX: float, maxX: float, minY: float, maxY: float) -> ogr.Geometry:
    """
    Random point inside a bounding box.

    Parameters
    ----------
    minX : float
        Minimum X.
    maxX : float
        Maximum X.
    minY : float
        Minimum Y.
    maxY : float
        Maximum Y.

    Returns
    -------
    osgeo.ogr.Geometry
        Point.
    """
    
    from glass.gp.gobj import new_pnt
    
    x = minX + (random.random() * (maxX - minX))
    y = minY + (random.random() * (maxY - minY))
    
    pnt = new_pnt(x, y)
    
    return pnt


def gen_near_random_points(row: pd.Series) -> pd.Series:
    """
    Replace a row geometry by a MultiPoint with the original point and 20 random
    points within 20 units (for ``DataFrame.apply``).

    Parameters
    ----------
    row : pandas.Series
        Row with ``x`` and ``y``.

    Returns
    -------
    pandas.Series
        Row with the new ``geometry``.
    """

    from shapely.geometry import MultiPoint

    mp = [(row.x, row.y)]
    
    for i in range(20):
        plx = random.randint(0, 1)
        ply = random.randint(0, 1)
        
        dx = random.randint(1, 20)
        dy = random.randint(1, 20)
        
        cx = row.x + dx if plx else row.x - dx
        cy = row.y + dy if ply else row.y - dy
        
        mp.append((cx, cy))
    
    row["geometry"] = MultiPoint(mp)
    
    return row


def grs_random_points(inShp: str, nPoints: int, outShp: str, npoints_in_all_poly: bool | None = None, cmd: bool | None = None) -> str:
    """
    Random points restricted to the areas of a GRASS GIS vector (``v.random``).

    Parameters
    ----------
    inShp : str
        GRASS vector used as restriction.
    nPoints : int
        Number of points.
    outShp : str
        Output GRASS vector.
    npoints_in_all_poly : bool, optional
        Generate ``nPoints`` in each polygon (``-a``).
    cmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``outShp``.
    """
    
    if not cmd:
        from grass.pygrass.modules import Module

        fl = 'a' if npoints_in_all_poly else ''
        
        aleatorio = Module(
            "v.random", output=outShp, npoints=nPoints,
            restrict=inShp, flags=fl,
            overwrite=True, run_=False
        )
        aleatorio()
    
    else:
        fl = '-a ' if npoints_in_all_poly else ''

        ocmd = execmd((
            f"v.random output={outShp} npoints={str(nPoints)} "
            f"restrict={inShp} {fl}"
            "--overwrite --quiet"
        ))
        
    return outShp


def sample_to_points(points: str, col_name: str, rst: str) -> None:
    """
    Upload raster values at point locations to the attribute table
    (``v.what.rast``).

    Parameters
    ----------
    points : str
        GRASS point vector.
    col_name : str
        Column receiving the values.
    rst : str
        GRASS raster.
    """
    
    from grass.pygrass.modules import Module
    
    m = Module(
        "v.what.rast", map=points, raster=rst,
        column=col_name, run_=False, quiet=True
    )
    
    m()


def rst_random_pnt(rst: str, npnt: int, outvec: str) -> str:
    """
    Random points on the non-null cells of a raster (``r.random``).

    Parameters
    ----------
    rst : str
        GRASS raster.
    npnt : int
        Number of points.
    outvec : str
        Output GRASS vector.

    Returns
    -------
    str
        ``outvec``.
    """
    
    from grass.pygrass.modules import Module

    m = Module(
        "r.random", input=rst, npoints=npnt, vector=outvec,
        overwrite=True, run_=False, quiet=True
    ); m()
    
    return outvec


def pg_random_points(constrain: str, npoints: int, out_random: str) -> str:
    """
    Random points inside each polygon of a file (PostGIS ``ST_GeneratePoints``).

    Parameters
    ----------
    constrain : str
        Polygon file.
    npoints : int
        Points per polygon.
    out_random : str
        Output file (a database with its name is created).

    Returns
    -------
    str
        ``out_random``.
    """

    from glass.sql.db  import create_pgdb
    from glass.rd.shp  import shp_to_obj
    from glass.pys.oss import fprop
    from glass.sql.q   import q_to_ntbl
    from glass.it.shp  import dbtbl_to_shp

    # Create database
    work_db = create_pgdb(fprop(out_random, 'fn'))

    # Get constrains data
    consdf = shp_to_obj(constrain)


    # create random points for each feature in constrain
    qs = []
    for idx, row in consdf.iterrows():
        # Get constrain geometry
        geom_wkt = row.geometry.wkt
    
        # Create random points query
        rquery = (
            f"SELECT {str(idx)} AS idx, (ST_DumpPoints(ST_GeneratePoints("
                f"ST_GeomFromText('{geom_wkt}'), {str(npoints)}"
            "))).geom AS geom "
        )
        qs.append(rquery)

    # Create random points table
    random_tbl = q_to_ntbl(
        work_db, work_db, " UNION ALL ".join(qs)
    )
    # Export random points to file
    dbtbl_to_shp(work_db, random_tbl, 'geom', out_random)

    return out_random

