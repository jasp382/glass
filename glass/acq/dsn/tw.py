"""
Methods to extract data from Twitter
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd
    import pandas as pd


def search_tweets(lat: float | None = None, lng: float | None = None, radius: float | None = None,
                  keyword: str | None = None, NR_ITEMS: int = 500, only_geo: bool | None = None,
                  __lang: str | None = None, key: dict | None = None, resultType: str = 'mixed',
                  drop_cols: list[str] | None = None, in_geom: str | None = None,
                  epsg: int | None = None) -> pd.DataFrame:
    """
    Search tweets by keyword and/or circle (Twitter API v1.1, ``tweepy``).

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
    NR_ITEMS : int, default 500
        Maximum number of tweets.
    only_geo : bool, optional
        Return only geolocated tweets.
    __lang : str, optional
        Language code.
    key : dict, optional
        API credentials.
    resultType : str, default 'mixed'
        ``'mixed'``, ``'recent'`` or ``'popular'``.
    drop_cols : list of str, optional
        Columns to drop.
    in_geom : str, optional
        Search circle file (needs ``epsg``).
    epsg : int, optional
        EPSG code of ``in_geom``.

    Returns
    -------
    pandas.DataFrame
        Tweets.

    Raises
    ------
    ValueError
        If no query is given or the location parameters are incomplete.

    Notes
    -----
    The free Twitter/X v1.1 search API is no longer available.
    """
    
    import tweepy;       import pandas as pd
    from glass.pd.cols import listval_to_newcols
    from glass.pys       import obj_to_lst

    if not lat and not lng and not radius and not in_geom and not keyword:
        raise ValueError('No query parameters were provided. Nothing to do')

    if in_geom and not epsg:
        raise ValueError('inGeom implies epsg')

    if lat:
        if not lng or not radius:
            raise ValueError('lat implies lng and radius')
    
    if lng:
        if not lat or not radius:
            raise ValueError('lng implies lat and radius')
    
    if radius:
        if not lat or not lng:
            raise ValueError('radius implies lat and lng')
    
    if in_geom:
        from glass.prop.feat.bf import getBufferParam

        lng, lat, radius = getBufferParam(in_geom, epsg, outSRS=4326)

        radius = float(radius) / 1000
    
    if not key:
        from glass.cons.dsn import tw_key

        key = tw_key(allkeys=False)

    TOKEN, SECRET, CONSUMER_KEY, CONSUMER_SECRET = key['TOKEN'],\
        key['SECRET'], key['CONSUMER_KEY'], key['CONSUMER_SECRET']
    
    resultType = None if resultType == 'mixed' else resultType
    
    # Give our credentials to the Twitter API
    auth = tweepy.OAuthHandler(CONSUMER_KEY, CONSUMER_SECRET)
    
    auth.set_access_token(TOKEN, SECRET)
    
    api = tweepy.API(auth)
    
    # Request data from twitter
    keyword = '' if not keyword else keyword
    
    if not lat or not lng or not radius:
        data = [i._json for i in tweepy.Cursor(
            api.search, q=keyword, lang=__lang, count=50,
            result_type=resultType
        ).items(NR_ITEMS)]
    
    else:
        __geostr = f'{str(lat)},{str(lng)},{str(radius)}km'
        
        data = [i._json for i in tweepy.Cursor(
            api.search, q=keyword, geocode=__geostr, lang=__lang,
            count=50, result_type=resultType
        ).items(NR_ITEMS)]
    
    data = pd.DataFrame(data)
    
    if not data.shape[0]:
        return data
    
    data.rename(columns={
        "id"   : "fid", "created_at" : "tweet_time",
        "lang" : "tweet_lang"
    }, inplace=True)
    
    if "place" in data.columns.values:
        from shapely.geometry import shape
        
        def get_wkt(x):
            if type(x) == dict:
                g = shape(x)
            
                return str(g.wkt)
            
            else:
                return 'None'
        
        # Split in several columns
        data = listval_to_newcols(data, "place")
        
        cols = list(data.columns.values)
        colsRename = {}
        for c in cols:
            if c == "name":
                colsRename[c] = "place_name"
            elif c == "country":
                colsRename[c] = "place_country"
            elif c == "country_code":
                colsRename[c] = "place_countryc"
            elif c == "id":
                colsRename[c] = "place_id"
            else:
                continue
        
        data.rename(columns=colsRename, inplace=True)
        
        if 'bounding_box' in data.columns.values:
            data.loc[:, "place_box"] = data.bounding_box.apply(get_wkt)
        
        else:
            data.loc[:, "place_box"] = 'None'
    
    cols = list(data.columns.values)
    
    INTEREST_COLS = [
        'user', 'text', 'fid', 'geo', 'tweet_time', 'retweeted',
        'tweet_lang', 'place_name', 'place_country', 'place_countryc',
        'place_id', 'place_box'
    ]
    
    delCols = [x for x in cols if x not in INTEREST_COLS]
    
    data.drop(delCols, axis=1, inplace=True)
    
    dfGeom = data[data.geo.astype(str) != 'None']
    
    if only_geo and not dfGeom.shape[0]:
        return dfGeom
    
    elif not only_geo and not dfGeom.shape[0]:
        result = data
        
        result.loc[:, "latitude"]  = result.geo
        result.loc[:, "longitude"] = result.geo
        result.drop("geo", axis=1, inplace=True)
    
    else:
        dfGeom = pd.concat([
            dfGeom.drop(["geo"], axis=1),
            dfGeom.geo.apply(pd.Series)
        ], axis=1)
        
        dfGeom = pd.concat([
            dfGeom.drop(["coordinates"], axis=1),
            dfGeom.coordinates.apply(pd.Series)
        ], axis=1)
        
        dfGeom.rename(columns={0 : 'latitude', 1 : 'longitude'}, inplace=True)
        
        dfGeom.drop("type", axis=1, inplace=True)
        
        if only_geo:
            result = dfGeom
        
        else:
            dfNoGeom = data[data.geo.astype(str) == 'None']
            dfNoGeom.loc[:, "latitude"]  = dfNoGeom.geo
            dfNoGeom.loc[:, "longitude"] = dfNoGeom.geo
            
            dfNoGeom.drop("geo", axis=1, inplace=True)
            
            result = dfGeom.append(dfNoGeom, ignore_index=True)
    
    result = pd.concat([
        result.drop(["user"], axis=1),
        result["user"].apply(pd.Series)
    ], axis=1)
    
    result.rename(columns={
        'screen_name' : 'user', 'id' : 'user_id', 'location' : 'user_location',
        'name' : 'username'
    }, inplace=True)
    
    INTEREST_COLS += [
        'followers_count', 'user_id', 'user_location', 'username',
        'latitude', 'longitude'
    ]
    cols = list(result.columns.values)
    delCols = [c for c in cols if c not in INTEREST_COLS]
    
    result.drop(delCols, axis=1, inplace=True)
    
    result.loc[:, "url"] = 'https://twitter.com/' + \
        result.user.astype(str) + '/status/' + \
        result.fid.astype(str)
    
    result.loc[:, "keyword"] = keyword if keyword else 'nan'

    # Delete unwanted columns
    drop_cols = obj_to_lst(drop_cols)

    if drop_cols:
        result.drop(drop_cols, axis=1, inplace=True)
    
    return result


def search_places(_lat: float, lng: float, radius: float) -> object:
    """
    Search Twitter places near a location.

    Parameters
    ----------
    _lat : float
        Latitude.
    lng : float
        Longitude.
    radius : float
        Radius.

    Returns
    -------
    object
        API response.
    """
    
    import tweepy
    
    # Give our credentials to the Twitter API
    auth = tweepy.OAuthHandler(
        TWITTER_TOKEN['CONSUMER_KEY'], TWITTER_TOKEN['CONSUMER_SECRET']
    )

    auth.set_access_token(
        TWITTER_TOKEN['TOKEN'], TWITTER_TOKEN['SECRET']
    )

    api = tweepy.API(auth_handler=auth)
    
    # Reqest data from twitter
    data = api.reverse_geocode(lat=_lat, long=lng,
        accuracy=radius
    )
    
    return data


def geotweets_location(inGeom: str | dict | list | tuple, epsg_in: int, keyword: str | None = None, epsg_out: int = 4326,
                       onlySearchAreaContained: bool = True, keyToUse: dict | None = None) -> gpd.GeoDataFrame | int:
    """
    Geolocated tweets inside a search circle.

    Parameters
    ----------
    inGeom : str, dict, list or tuple
        Buffer file, ``{'x', 'y', 'r'}`` (metres) or ``[x, y, r]``.
    epsg_in : int
        EPSG code.
    keyword : str, optional
        Keyword.
    epsg_out : int, default 4326
        Output EPSG code.
    onlySearchAreaContained : bool, default True
        Keep only tweets inside the circle.
    keyToUse : dict, optional
        API credentials.

    Returns
    -------
    geopandas.GeoDataFrame or int
        Tweets, or 0 when nothing is found.
    """
    
    from shapely.geometry     import Polygon, Point
    from geopandas            import GeoDataFrame
    from glass.prop.feat.bf import getBufferParam
    
    x_center, y_center, dist = getBufferParam(inGeom, epsg_in, outSRS=4326)
    
    # Extract data from Twitter
    data = search_tweets(
        lat=y_center, lng=x_center, radius=float(dist) / 1000,
        keyword=keyword, NR_ITEMS=500, only_geo=True, key=keyToUse
    )
    
    try:
        if not data:
            return 0
    except:
        pass
    
    # Pandas to GeoPandas
    geoms = [Point(xy) for xy in zip(data.longitude, data.latitude)]
    data.drop(["latitude", "longitude"], axis=1, inplace=True)
    gdata = GeoDataFrame(data, crs='EPSG:4326', geometry=geoms)
    
    if onlySearchAreaContained:
        from shapely.wkt               import loads
        from glass.prj.obj           import prj_ogrgeom
        from glass.gp.prox.bfing.obj import xy_to_buffer
        
        # Check if all retrieve points are within the search area
        _x_center, _y_center, _dist = getBufferParam(
            inGeom, epsg_in, outSRS=3857)
        
        search_area = xy_to_buffer(
            float(_x_center), float(_y_center), float(_dist)
        )
        search_area = prj_ogrgeom(search_area, 3857, 4326)
        search_area = loads(search_area.ExportToWkt())
        
        gdata["tst_geom"] = gdata["geometry"].intersects(search_area)
        gdata = gdata[gdata["tst_geom"] == True]
        
        gdata.reset_index(drop=True, inplace=True)
    
    gdata.drop("tst_geom", axis=1, inplace=True)
    
    if epsg_out != 4326:
        gdata = gdata.to_crs(f'EPSG:{str(epsg_out)}')
    
    return gdata


def tweets_to_shp(buffer_shp: str | dict | list | tuple, epsg_in: int, outshp: str, keyword: str | None = None,
                  epsg_out: int = 4326, __encoding__: str = 'plain_str', keyAPI: dict | None = None) -> str | int:
    """
    Write the geolocated tweets of a search circle to a file.

    Parameters
    ----------
    buffer_shp : str, dict, list or tuple
        Search circle.
    epsg_in : int
        EPSG code.
    outshp : str
        Output file.
    keyword : str, optional
        Keyword.
    epsg_out : int, default 4326
        Output EPSG code.
    __encoding__ : str, default 'plain_str'
        Text encoding mode.
    keyAPI : dict, optional
        API credentials.

    Returns
    -------
    str or int
        ``outshp``, or 0 when nothing is found.
    """
    
    from glass.wt.shp import df_to_shp
    
    tweets = geotweets_location(
        buffer_shp, epsg_in, keyword=keyword,
        epsg_out=epsg_out, keyToUse=keyAPI,
        onlySearchAreaContained=None
    )
    
    try:
        if not tweets:
            return 0
    except:
        pass
    
    df_to_shp(tweets, outshp)
    
    return outshp


def tweets_to_xls(outxls: str, searchword: str | None = None, searchGeom: str | None = None, srs: int | None = None,
                  lng: str = 'pt', NTW: int = 1000, twType: str = 'mixed', Key: dict | None = None) -> str | int:
    """
    Search tweets and write them to an Excel file.

    Parameters
    ----------
    outxls : str
        Output file.
    searchword : str, optional
        Keyword.
    searchGeom : str, optional
        Search circle file.
    srs : int, optional
        EPSG code of ``searchGeom``.
    lng : str, default 'pt'
        Language.
    NTW : int, default 1000
        Maximum number of tweets.
    twType : str, default 'mixed'
        Result type.
    Key : dict, optional
        API credentials.

    Returns
    -------
    str or int
        ``outxls``, or 0 when nothing is found.
    """
    
    from glass.wt import obj_to_tbl
    
    data = search_tweets(
        keyword=searchword, in_geom=searchGeom, epsg=srs,
        __lang=lng, NR_ITEMS=NTW, resultType=twType, key=Key
    )
    
    try:
        if not data:
            return 0
    except:
        pass
    
    obj_to_tbl(data, outxls, sheetsName='twitter')
    
    return outxls

