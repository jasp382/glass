"""
Open Route Service Related
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import requests


import requests as rq
import json

from glass.cons.ors import MAIN_URL
from glass.cons.ors import ors_token
from glass.pys.web import http_to_json


"""
Open Route Service API Data Processing
"""

"""
Open Route Service tools
"""



def directions(lat_o: float, lng_o: float, lat_d: float, lng_d: float, modeTransportation: str = 'foot-walking') -> dict:
    """
    Shortest path between two points (openrouteservice Directions).

    Parameters
    ----------
    lat_o : float
        Origin latitude.
    lng_o : float
        Origin longitude.
    lat_d : float
        Destination latitude.
    lng_d : float
        Destination longitude.
    modeTransportation : str, default 'foot-walking'
        Profile: ``driving-car``, ``driving-hgv``, ``cycling-*``, ``foot-
        walking``, ``foot-hiking``, ``wheelchair``.

    Returns
    -------
    dict
        Response JSON.
    """

    key = ors_token()
    
    URL = (
        f"{MAIN_URL}directions?api_key={key}&"
        f"coordinates={lng_o},{lat_o}|{lng_d},{lat_d},&"
        f"profile={modeTransportation}&preferences=fastest&"
        "format=geojson"
    )
    
    data = http_to_json(URL)
    
    return data


def isochrones(locations: list[list[float]], range: float | list[float], interval: float,
               modeTransportation: str = 'foot-walking', range_type: str = 'time') -> requests.Response:
    """
    Reachability areas around locations (openrouteservice Isochrones).

    Parameters
    ----------
    locations : list of list of float
        ``[[lon, lat], ...]``.
    range : float or list of float
        Maximum range(s) (seconds or metres).
    interval : float
        Interval between isochrones.
    modeTransportation : str, default 'foot-walking'
        Profile.
    range_type : str, default 'time'
        ``'time'`` or ``'distance'``.

    Returns
    -------
    requests.Response
        API response.
    """

    from glass.cons.ors import ISOCHRONES_URL

    key = ors_token()

    range_type = 'time' if range_type != 'time' and \
        range_type != 'distance' else range_type
    
    headers = {
        'Accept'        : 'application/json, application/geo+json, application/gpx+xml, img/png; charset=utf-8',
        'Authorization' : key,
        'Content-Type'  : 'application/json; charset=utf-8'
    }

    furl = f"{ISOCHRONES_URL}{modeTransportation}"

    body = {
        "locations"  : locations,
        "range"      : range if type(range) == list else [range],
        "interval"   : interval,
        "range_type" : range_type
    }

    #print(body)
    print(furl)
    
    rsp = rq.post(furl, json=body, headers=headers)
    
    return rsp


def isochrones_to_file(locations: list[list[float]], range: float | list[float], outFile: str,
                       modeTransportation: str = 'foot-walking', intervals: float | None = None,
                       range_type: str = 'time') -> str:
    """
    Request isochrones and save the GeoJSON response.

    Parameters
    ----------
    locations : list of list of float
        ``[[lon, lat], ...]``.
    range : float or list of float
        Range(s).
    outFile : str
        Output GeoJSON.
    modeTransportation : str, default 'foot-walking'
        Profile.
    intervals : float, optional
        Interval.
    range_type : str, default 'time'
        ``'time'`` or ``'distance'``.

    Returns
    -------
    str
        ``outFile``.
    """
    
    import json
    
    data = isochrones(
        locations, range, range_type,
        modeTransportation=modeTransportation,
        intervals=intervals
    )
    
    with open(outFile, 'w') as j:
        json.dump(data, j)
    
    return outFile


def matrix_od(locations: list[list[float]], idx_src: str | list[int] = "all", idx_dest: str | list[int] = "all",
              impedance: str = 'foot-walking') -> dict:
    """
    Time/distance matrix between locations (openrouteservice Matrix).

    Parameters
    ----------
    locations : list of list of float
        ``[[lon, lat], ...]``.
    idx_src : str or list of int, default 'all'
        Indexes of the sources.
    idx_dest : str or list of int, default 'all'
        Indexes of the destinations.
    impedance : str, default 'foot-walking'
        Profile.

    Returns
    -------
    dict
        ``{'code', 'json', 'reason', 'text'}``.
    """
    
    key = ors_token()

    body = {
        "locations"    : locations,
        "destinations" : idx_dest,
        "sources"      : idx_src
    }

    headers = {
        'Accept'        : 'application/json, application/geo+json, application/gpx+xml, img/png; charset=utf-8',
        'Authorization' : key,
        'Content-Type'  : 'application/json; charset=utf-8'
    }
    
    url = f"{MAIN_URL}matrix/{impedance}"
    
    rsp = rq.post(url, json=body, headers=headers)

    code, reas = rsp.status_code, rsp.reason

    if code == 200:
        return {
            "code" : code, "json" : rsp.json(),
            "reason" : reas, 'text' : None
        }
    
    else:
        return {
            "code" : code, "json" : None,
            "reason" : reas, 'text' : rsp.ext
        }


def path_from_coords_to_shp(latOrigin: float, lngOrigin: float, latDest: float, lngDest: float, outshp: str,
                            transmod: str = 'foot-walking', outepsg: int = 4326) -> str:
    """
    Shortest path between two points saved as a line file.

    Parameters
    ----------
    latOrigin : float
        Origin latitude.
    lngOrigin : float
        Origin longitude.
    latDest : float
        Destination latitude.
    lngDest : float
        Destination longitude.
    outshp : str
        Output file.
    transmod : str, default 'foot-walking'
        Profile.
    outepsg : int, default 4326
        Output EPSG code.

    Returns
    -------
    str
        ``outshp``.
    """
    
    import pandas
    from glass.it.pd  import df_to_geodf, json_obj_to_geodf
    from glass.wt.shp import df_to_shp
    
    path = directions(
        latOrigin, lngOrigin, latDest, lngDest,
        modeTransportation=transmod
    )
    
    geodf = json_obj_to_geodf(path, 4326)
    
    geodf.drop(['segments', 'bbox', 'way_points'], axis=1, inplace=True)
    
    geodf["summary"] = geodf['summary'][0]
    
    geodf = pandas.concat([
        geodf.drop(['summary'], axis=1),
        geodf['summary'].apply(pandas.Series)
    ], axis=1)
    
    geodf = df_to_geodf(geodf, "geometry", 4326)
    
    if outepsg != 4326:
        from glass.prj import proj
        geodf = proj(geodf, None, outepsg, api='pandas')
    
    return df_to_shp(geodf, outshp)


def servarea_from_points(pntShp: str, inEPSG: int, range: float | list[float], outShp: str,
                         mode: str = 'foot-walking', intervals: float | None = None) -> str:
    """
    Isochrones for every point of a file (threads).

    Parameters
    ----------
    pntShp : str
        Point file.
    inEPSG : int
        EPSG code of the points.
    range : float or list of float
        Range(s).
    outShp : str
        Output file.
    mode : str, default 'foot-walking'
        Profile.
    intervals : float, optional
        Interval.

    Returns
    -------
    str
        ``outShp``.

    Raises
    ------
    ValueError
        If the input is not a point file.
    """
    
    import time
    from threading        import Thread
    from shapely.geometry import shape

    from glass.rd         import tbl_to_obj
    from glass.pd.split   import df_split
    from glass.dtt.mge.pd import merge_df
    from glass.prop.shp   import get_gtype
    from glass.prj        import proj
    from glass.pd         import df_to_dict
    from glass.wt.shp     import df_to_shp
    from glass.tbl.col    import pointxy_to_cols
    from glass.it.pd      import obj_to_geodf
    
    # SHP TO GEODATAFRAME
    pntDf = tbl_to_obj(pntShp)
    
    # Check if SHPs are points
    inGeomType = get_gtype(pntDf, geomCol="geometry", gisApi='pandas')
    
    if inGeomType != 'Point' and inGeomType != 'MultiPoint':
        raise ValueError('The input geometry must be of type point')
    
    # Reproject geodf if necessary
    if inEPSG != 4326:
        pntDf = proj(pntDf, None, 4326, api='pandas')
    
    pntDf["old_fid"] = pntDf.index
    
    pntDf = pointxy_to_cols(
        pntDf, geomCol="geometry",
        colX="longitude", colY="latitude"
    )
    
    # Get Keys
    KEYS = get_keys()
    
    df_by_key = df_split(pntDf, KEYS.shape[0])
    
    keys_list = KEYS['key'].tolist()
    
    results = []
    
    def get_isochrones(df, key):
        pntDict = df_to_dict(df)
    
        for k in pntDict:
            iso = isochrones(
                f'{pntDict[k]["longitude"]},{pntDict[k]["latitude"]}',
                range, range_type='time', modeTransportation=mode,
                intervals=intervals
            )
        
            pntDict[k]["geometry"] = shape(iso["features"][0]["geometry"])
        
            time.sleep(5)
    
            pntDf = obj_to_geodf(pntDict, "geometry", 4326)
        
        results.append(pntDf)
    
    # Create threads
    thrds = []
    i = 1
    for df in df_by_key:
        thrds.append(Thread(
            name=f'tk{str(i)}', target=get_isochrones,
            args=(df, keys_list[i - 1])
        ))
        i += 1
    
    # Start all threads
    for thr in thrds:
        thr.start()
    
    # Wait for all threads to finish
    for thr in thrds:
        thr.join()
    
    # Join all dataframes
    pntDf = merge_df(results, ignIndex=False)
    
    if inEPSG != 4326:
        pntDf = proj(pntDf, None, inEPSG, api='pandas')
    
    return df_to_shp(pntDf, outShp)


def cost_od(shpOrigins: str, shpDestinations: str, epsgOrigins: int, epsgDestinations: int, table_result: str,
            mode: str = 'foot-walking') -> str:
    """
    Origin-destination cost matrix between two point files (openrouteservice
    Matrix, in batches).

    Parameters
    ----------
    shpOrigins : str
        Origin points.
    shpDestinations : str
        Destination points.
    epsgOrigins : int
        EPSG code of the origins.
    epsgDestinations : int
        EPSG code of the destinations.
    table_result : str
        Output table.
    mode : str, default 'foot-walking'
        Profile.

    Returns
    -------
    str
        ``table_result``.

    Raises
    ------
    ValueError
        If an input is not a point file.
    """
    
    import pandas
    from threading        import Thread
    from glass.rd         import tbl_to_obj
    from glass.pd.split   import df_split
    from glass.tbl.col    import pointxy_to_cols
    from glass.prj        import proj
    from glass.dtt.mge.pd import merge_df
    from glass.prop.shp   import get_gtype
    from glass.wt         import obj_to_tbl
    
    origensDf = tbl_to_obj(     shpOrigins)
    destinoDf = tbl_to_obj(shpDestinations)
    
    # Check if SHPs are points
    inGeomType = get_gtype(origensDf, geomCol="geometry", gisApi='pandas')
    
    if inGeomType != 'Point' and inGeomType != 'MultiPoint':
        raise ValueError('The input geometry must be of type point')
    
    inGeomType = get_gtype(destinoDf, geomCol="geometry", gisApi='pandas')
    
    if inGeomType != 'Point' and inGeomType != 'MultiPoint':
        raise ValueError('The input geometry must be of type point')
    
    # Re-project if needed
    if epsgOrigins != 4326:
        origensDf = proj(origensDf, None, 4326, api='pandas')
    
    if epsgDestinations != 4326:
        destinoDf = proj(destinoDf, None, 4326, api='pandas')
    
    origensDf = pointxy_to_cols(
        origensDf, geomCol="geometry",
        colX="longitude", colY="latitude"
    ); destinoDf = pointxy_to_cols(
        destinoDf, geomCol="geometry",
        colX="longitude", colY="latitude"
    )
    
    origensDf["location"] = origensDf.longitude.astype(str) + "," + \
        origensDf.latitude.astype(str)
    destinoDf["location"] = destinoDf.longitude.astype(str) + "," + \
        destinoDf.latitude.astype(str)
    
    origensDf["old_fid"] = origensDf.index
    destinoDf["old_fid"] = destinoDf.index
    
    # Get Keys
    KEYS = get_keys()

    origensByKey = df_split(origensDf, KEYS.shape[0])

    lst_keys = KEYS["key"].tolist()
    
    # Produce matrix
    results = []
    def get_matrix(origins, key):
        origins.reset_index(inplace=True)
        origins["rqst_idx"] = origins.index.astype(str)
        
        destinations = destinoDf.copy()
        
        strSource = origins.location.str.cat(sep="|")
        idxSource = origins.rqst_idx.str.cat(sep=",")
        
        destinations["rqst_idx"] = destinations.old_fid + origins.shape[0]
        destinations["rqst_idx"] = destinations.rqst_idx.astype(str)
        strDestin = destinations.location.str.cat(sep="|")
        idxDestin = destinations.rqst_idx.str.cat(sep=",")
        
        rslt = matrix_od(
            strSource + "|" + strDestin,
            idxSources=idxSource, idxDestinations=idxDestin,
            useKey=key, modeTransportation=mode
        )
        
        rslt = pandas.DataFrame(rslt["durations"])
        
        originsFID = origins.old_fid.tolist()
        destinaFID = destinations.old_fid.tolist()
        
        mm = []
        for lnh in range(len(originsFID)):
            for col in range(len(destinaFID)):
                ll = [
                    originsFID[lnh], destinaFID[col], rslt.iloc[lnh, col]
                ]
                mm.append(ll)
        
        matrix = pandas.DataFrame(
            mm, columns=["fid_origin", "fid_destin", "cost"])
        
        results.append(matrix)
    
    # Create threads
    thrds = []
    i= 1
    for df in origensByKey:
        thrds.append(Thread(
            name=f"tk{str(i)}", target=get_matrix,
            args=(df, lst_keys[i - 1])
        ))
        i += 1
    
    # Start all threads
    for thr in thrds:
        thr.start()
    
    # Wait for all threads to finish
    for thr in thrds:
        thr.join()
    
    # Join all dataframes
    RESULT = merge_df(results, ignIndex=False)
    
    RESULT = RESULT.merge(
        origensDf             , how='inner',
        left_on=["fid_origin"], right_on=["old_fid"]
    ); RESULT.drop([
        x for x in origensDf.columns.values if x != "geometry"],
        axis=1, inplace=True
    ); RESULT.rename(columns={"geometry" : "origin_geom"}, inplace=True)
    
    RESULT = RESULT.merge(
        destinoDf, how='inner',
        left_on=["fid_destin"], right_on=["old_fid"]
    ); RESULT.drop([
        x for x in destinoDf.columns.values if x != "geometry"],
        axis=1, inplace=True
    ); RESULT.rename(columns={"geometry" : "destin_geom"}, inplace=True)
    
    RESULT["origin_geom"] = RESULT.origin_geom.astype(str)
    RESULT["destin_geom"] = RESULT.destin_geom.astype(str)
    
    return obj_to_tbl(RESULT, table_result)

