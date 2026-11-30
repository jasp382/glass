"""
Methods to extract data from Flickr
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd
    import pandas as pd


# Flickr
FLICKR_PUBLIC = ''
FLICKR_SECRET = ''

def search_photos(lat: float | None = None, lng: float | None = None, radius: float | None = None,
                  keyword: str | None = None, apiKey: dict | None = None) -> pd.DataFrame | None:
    """
    Search Flickr photos by keyword and/or location.

    Parameters
    ----------
    lat : float, optional
        Latitude.
    lng : float, optional
        Longitude.
    radius : float, optional
        Radius (km).
    keyword : str, optional
        Keyword.
    apiKey : dict, optional
        API key and secret (default from ``glass.cons``).

    Returns
    -------
    pandas.DataFrame or None
        Photos.
    """
    
    import pandas
    from flickrapi       import FlickrAPI
    from glass.pd.cols import listval_to_newcols
    
    if apiKey:
        FLIC_PUB, FLIC_SEC = apiKey
    else:
        FLIC_PUB, FLIC_SEC = FLICKR_PUBLIC, FLICKR_SECRET
    
    flickr_engine = FlickrAPI(
        FLIC_PUB, FLIC_SEC, format='parsed-json', store_token=False
    )
    
    extras = 'url_l,geo,date_taken,date_upload,description'
    
    keywords = '' if not keyword else keyword
    
    if not lat or not lng or not radius:
        data = flickr_engine.photos.search(
            text=keyword, pp=500, extras=extras
        )
    
    else:
        data = flickr_engine.photos.search(
            text=keyword, lat=lat, lon=lng, radius=radius, pp=500,
            extras=extras
        )
    
    photos_array = pandas.DataFrame(data['photos']['photo'])
    
    if not photos_array.shape[0]:
        return None
    
    photos_array = listval_to_newcols(photos_array, "description")
    
    return photos_array


def photos_location(buffer_shp: str | dict | list | tuple, epsg_in: int, keyword: str | None = None, epsg_out: int = 4326,
                    onlySearchAreaContained: bool = True, keyToUse: dict | None = None) -> gpd.GeoDataFrame | int:
    """
    Geolocated Flickr photos inside a search circle.

    Parameters
    ----------
    buffer_shp : str, dict, list or tuple
        Buffer file, ``{'x', 'y', 'r'}`` (metres) or ``[x, y, r]``.
    epsg_in : int
        EPSG code of the buffer.
    keyword : str, optional
        Keyword.
    epsg_out : int, default 4326
        Output EPSG code.
    onlySearchAreaContained : bool, default True
        Keep only photos inside the circle.
    keyToUse : dict, optional
        API key.

    Returns
    -------
    geopandas.GeoDataFrame or int
        Photos, or 0 when nothing is found.
    """
    
    import pandas
    from shapely.geometry          import Polygon, Point
    from shapely.wkt               import loads
    from geopandas                 import GeoDataFrame
    from glass.gp.prox.bfing.obj import xy_to_buffer
    from glass.prop.feat.bf      import getBufferParam
    from glass.prj.obj           import prj_ogrgeom
    
    x_center, y_center, dist = getBufferParam(buffer_shp, epsg_in, outSRS=4326)
    
    # Retrive data from Flickr
    photos = search_photos(
        lat=y_center, lng=x_center, radius=float(dist) / 1000,
        keyword=keyword, apiKey=keyToUse
    )
    
    try:
        if not photos:
            # Return noData
            return 0
    except:
        pass
    
    photos['longitude'] = photos['longitude'].astype(float)
    photos['latitude']  = photos['latitude'].astype(float)
    
    geoms = [Point(xy) for xy in zip(photos.longitude, photos.latitude)]
    gdata = GeoDataFrame(photos, crs='EPSG:4326', geometry=geoms)
    
    if onlySearchAreaContained:
        _x_center, _y_center, _dist = getBufferParam(
            buffer_shp, epsg_in, outSRS=3857)
        # Check if all retrieve points are within the search area
        search_area = xy_to_buffer(
            float(_x_center), float(_y_center), float(_dist))
        search_area = prj_ogrgeom(search_area, 3857, 4326)
        search_area = loads(search_area.ExportToWkt())
        
        gdata["tst_geom"] = gdata["geometry"].intersects(search_area)
        gdata = gdata[gdata["tst_geom"] == True]
        
        gdata.reset_index(drop=True, inplace=True)
    
    gdata["fid"] = gdata["id"]
    
    if "url_l" in gdata.columns.values:
        gdata["url"] = gdata["url_l"]
    else:
        gdata["url"] = 'None'
    
    gdata["description"] = gdata["_content"]
        
    # Drop irrelevant fields
    cols = list(gdata.columns.values)
    delCols = []
    
    for col in cols:
        if col != 'geometry' and  col != 'description' and \
            col != 'fid' and col != 'url' and col != 'datetaken' \
            and col != 'dateupload' and col != 'title':
            delCols.append(col)
        else:
            continue
    
    gdata.drop(delCols, axis=1, inplace=True)
    
    if epsg_out != 4326:
        gdata = gdata.to_crs(f'EPSG:{str(epsg_out)}')
    
    return gdata


def photos_to_shp(buffer_shp: str | dict | list | tuple, epsg_in: int, outshp: str, keyword: str | None = None,
                  epsg_out: int = 4326, apikey: dict | None = None, onlyInsideInput: bool = True) -> str | int:
    """
    Write the Flickr photos of a search circle to a file.

    Parameters
    ----------
    buffer_shp : str, dict, list or tuple
        Search circle (see :func:`photos_location`).
    epsg_in : int
        EPSG code of the circle.
    outshp : str
        Output file.
    keyword : str, optional
        Keyword.
    epsg_out : int, default 4326
        Output EPSG code.
    apikey : dict, optional
        API key.
    onlyInsideInput : bool, default True
        Keep only photos inside the circle.

    Returns
    -------
    str or int
        ``outshp``, or 0 when nothing is found.
    """
    
    from glass.wt.shp import df_to_shp
    
    photos = photos_location(
        buffer_shp, epsg_in, keyword=keyword, epsg_out=epsg_out,
        keyToUse=apikey, onlySearchAreaContained=onlyInsideInput
    )
    
    try:
        if not photos: return 0
    except: pass
    
    df_to_shp(photos, outshp)
    
    return outshp

