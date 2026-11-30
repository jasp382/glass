"""
Querying by location and extract data location
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd



def places_by_query(bfShp: str | dict | list | tuple, epsgIn: int, keyword: str | None = None, epsgOut: int = 4326,
                    _limit: str = '100', onlySearchAreaContained: bool | None = True) -> gpd.GeoDataFrame | int:
    """
    Facebook places inside a search circle.

    Parameters
    ----------
    bfShp : str, dict, list or tuple
        Buffer file, ``{'x', 'y', 'r'}`` or ``[x, y, r]``.
    epsgIn : int
        EPSG code of the buffer.
    keyword : str, optional
        Search keyword.
    epsgOut : int, default 4326
        Output EPSG code.
    _limit : str, default '100'
        Maximum number of places.
    onlySearchAreaContained : bool, default True
        Keep only places inside the circle.

    Returns
    -------
    geopandas.GeoDataFrame or int
        Places, or 0 when nothing is found.
    """
    
    import pandas
    from geopandas               import GeoDataFrame
    from shapely.geometry        import Polygon, Point
    from glass.prop.feat.bf      import getBufferParam
    from glass.acq.dsn.fb.search import by_query
    
    search_type = 'place'
    
    x_center, y_center, dist = getBufferParam(bfShp, epsgIn, outSRS=4326)
    
    data = by_query(
        search_type, keyword=keyword,
        x_center=x_center, y_center=y_center, dist=dist,
        limit=_limit, face_fields=[
            "location", "name", "category_list", "about",
            "checkins", "description", "fan_count"
        ]
    )
    
    try:
        if not data:
            # Return NoData
            return 0
    except:
        pass
    
    # Sanitize category_list field
    data = pandas.concat([
        data.drop(["category_list"], axis=1),
        data["category_list"].apply(pandas.Series)
    ], axis=1)
    
    _int_cols = [
        c for c in data.columns.values if type(c) == int
    ]
    __int_cols = {
        x : f"col_{str(x)}" for x in _int_cols
    }
    data.rename(columns=__int_cols, inplace=True)
    data.rename(columns={"id" : "id_1", "name" : "name_1"}, inplace=True)
    
    for k in __int_cols:
        data = pandas.concat([
            data.drop([__int_cols[k]], axis=1),
            data[__int_cols[k]].apply(pandas.Series)
        ], axis=1)
        
        data.rename(columns={
            'id' : 'id_' + str(k+2),
            'name' : 'name_' + str(k+2)
        }, inplace=True)
        
        if 0 in list(data.columns.values):
            data.drop([0], axis=1, inplace=True)
    
    # Pandas dataframe to Geopandas Dataframe
    geoms = [Point(xy) for xy in zip(data.longitude, data.latitude)]
    data.drop(["latitude", "longitude"], axis=1, inplace=True)
    gdata = GeoDataFrame(data, crs='EPSG:4326', geometry=geoms)
    
    if onlySearchAreaContained:
        from shapely.wkt             import loads
        from glass.prj.obj           import prj_ogrgeom
        from glass.gp.prox.bfing.obj import xy_to_buffer
        
        # Check if all retrieve points are within the search area
        _x_center, _y_center, _dist = getBufferParam(
            bfShp, epsgIn, outSRS=3857
        )
        
        search_area = xy_to_buffer(
            float(_x_center), float(_y_center), float(_dist)
        )
        search_area = prj_ogrgeom(search_area, 3857, 4326)
        search_area = loads(search_area.ExportToWkt())
        
        gdata["tst_geom"] = gdata["geometry"].intersects(search_area)
        gdata = gdata[gdata["tst_geom"] == True]
        
        gdata.reset_index(drop=True, inplace=True)
    
    # Sanitize id
    gdata["fid"]     = gdata["id_1"]
    gdata["fb_type"] = search_type
    
    __DROP_COLS = ["id_1", "city", "country", "street", "zip", "located_in"]
    DROP_COLS = [c for c in __DROP_COLS if c in gdata.columns.values]
    if onlySearchAreaContained:
        DROP_COLS.append("tst_geom")
    
    gdata.drop(DROP_COLS, axis=1, inplace=True)
    
    if epsgOut != 4326:
        gdata = gdata.to_crs(f'EPSG:{str(epsgOut)}')
    
    return gdata


def places_to_shp(searchArea: str | dict | list | tuple, epsgIn: int, epsgOut: int, outShp: str,
                  keyword_: str | None = None, onlySearchArea: bool = True) -> str | int:
    """
    Write the Facebook places of a search circle to a file.

    Parameters
    ----------
    searchArea : str, dict, list or tuple
        Search circle (see :func:`places_by_query`).
    epsgIn : int
        EPSG code of the circle.
    epsgOut : int
        Output EPSG code.
    outShp : str
        Output file.
    keyword_ : str, optional
        Search keyword.
    onlySearchArea : bool, default True
        Keep only places inside the circle.

    Returns
    -------
    str or int
        ``outShp``, or 0 when nothing is found.
    """
    
    from glass.wt.shp import df_to_shp
    
    places = places_by_query(
        searchArea, epsgIn, keyword=keyword_, epsgOut=epsgOut,
        onlySearchAreaContained=onlySearchArea
    )
    
    try:
        if not places: return 0
    except:
        pass
    
    df_to_shp(places, outShp)
    
    return outShp

