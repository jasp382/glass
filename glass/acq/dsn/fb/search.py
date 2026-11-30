"""
Uses for Search Endpoint of the Facebook Graph API
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


from . import FACEBOOK_GRAPH_URL
from . import FACEBOOK_TOKEN


def by_query(search_type: str, keyword: str | None = None, x_center: float | None = None, y_center: float | None = None,
             dist: float | None = None, limit: str = '100', face_fields: list[str] | None = None) -> pd.DataFrame | None:
    """
    Search the Facebook Graph API by keyword, type and/or location.

    Parameters
    ----------
    search_type : str
        ``'user'``, ``'page'``, ``'event'``, ``'place'`` or ``'placetopic'``.
    keyword : str, optional
        Keyword.
    x_center : float, optional
        Longitude of the centre.
    y_center : float, optional
        Latitude of the centre.
    dist : float, optional
        Distance from the centre (metres).
    limit : str, default '100'
        Maximum number of results.
    face_fields : list of str, optional
        Fields to return.

    Returns
    -------
    pandas.DataFrame or None
        Results.
    """
    
    import pandas
    from glass.pys     import obj_to_lst
    from glass.pys.web import http_to_json
    
    # Deal with spaces in the keyword expression and with special characters
    keyword = keyword.replace(' ', '%20') if keyword and ' ' in keyword \
        else keyword
    
    face_fields = obj_to_lst(face_fields)

    URL = (
        '{graph}search?access_token={_id}|{scrt}'
        '{_q}{typ}{cnt}{dst}{lmt}{flds}'
    ).format(
        graph=FACEBOOK_GRAPH_URL,
        _id  = FACEBOOK_TOKEN['APP_ID'],
        scrt = FACEBOOK_TOKEN['APP_SECRET'],
        _q   = '' if not keyword else f'&q={keyword}',
        typ  = f'&type={search_type}',
        cnt  = '' if not x_center and not y_center else f'&center={y_center},{x_center}',
        dst  = '' if not dist else f'&distance={dist}',
        lmt  = '' if not limit else f'&limit={str(limit)}',
        flds = '' if not face_fields else f"&fields={','.join(face_fields)}"
    )
    
    face_table = pandas.DataFrame(http_to_json(URL)['data'])
    
    if not face_table.shape[0]:
        return None
    
    face_table["url"] = "https://facebook.com//" + face_table["id"]
    
    if face_fields:
        if "location" in face_fields:
            face_table = pandas.concat([
                face_table.drop(["location"], axis=1),
                face_table["location"].apply(pandas.Series)
            ], axis=1)
    
    return face_table

