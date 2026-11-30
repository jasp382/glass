"""
Methods to extract data from facebook
"""

from __future__ import annotations

# ------------------------------ #
"""
Global Variables
"""
FACEBOOK_GRAPH_URL = "https://graph.facebook.com/"

FACEBOOK_TOKEN = {
    'APP_SECRET': "c45d19b6c7d1d0fa1889d449549192e4",
    'APP_ID': "116607492275076",
    'USER_TOKEN': ('')
}

FACEBOOK_DATA_TYPES = [
    'posts', 'photos', 'videos', 'locations'
]

FACEBOOK_SEARCH_TYPES = [
    'user', 'page', 'event', 'place', 'placetopic'
]

FACEBOOK_NODE_FIELDS = {
    'posts': [
        'id', 'created_time', 'description', 'from', 'link',
        'message', 'message_tags', 'name', 'permalink_url', 'picture',
        'place', 'properties', 'shares', 'source', 'story', 'status_type',
        'story_tags', 'to', 'type', 'updated_time', 'with_tags'
        #'admin_creator', 'application', 'call_to_action', 'caption',
        #'feed_targeting, 'icon', 'instagram_eligibility', 'privacy',
        #'promotable_id', 'promotion_status'
    ]
}
# ------------------------------ #


def get_location(facebook_id: str | int) -> tuple[float, float]:
    """
    Location of a Facebook object (Graph API).

    Parameters
    ----------
    facebook_id : str or int
        Object id.

    Returns
    -------
    tuple of float
        (longitude, latitude).
    """
    
    from glass.pys.web import http_to_json
    
    url = (
        f"{FACEBOOK_GRAPH_URL}{str(facebook_id)}?fields=location&"
        f"access_token={FACEBOOK_TOKEN['APP_ID']}|"
        f"{FACEBOOK_TOKEN['APP_SECRET']}"
    )
    
    data = http_to_json(url)['location']
    
    return data['longitude'], data['latitude']


def get_all_fields_by_id(facebook_id: str | int, data_type: str) -> dict:
    """
    All fields of a Facebook object (post, photo, video...).

    Parameters
    ----------
    facebook_id : str or int
        Object id.
    data_type : str
        Key of ``FACEBOOK_NODE_FIELDS``.

    Returns
    -------
    dict
        Response JSON.
    """
    
    from glass.pys.web import http_to_json
    
    url = (
        f"{FACEBOOK_GRAPH_URL}{str(facebook_id)}/?"
        f"fields={','.join(FACEBOOK_NODE_FIELDS[data_type])}&"
        f"access_token={FACEBOOK_TOKEN['APP_ID']}|"
        f"{FACEBOOK_TOKEN['APP_SECRET']}"
    )
    
    data = http_to_json(url)
    
    return data


def search_pages_and_retrieve_data(search_words: str) -> object:
    """
    Search Facebook pages by name.

    Parameters
    ----------
    search_words : str
        Search text.

    Returns
    -------
    object
        Pages found.

    Notes
    -----
    The Graph API page search endpoint has been discontinued.
    """
    
    # Search for pages
    fb_pages = search_by_query('page', search_words)
    
    # Retrive data from each page
    for page in fb_pages:
        page['posts'] = extract_by_page(str(page['id']), 'posts')
        for post in page['posts']:
            post['data'] = get_all_fields_by_id(str(post['id']), 'posts')
        
        page['photos'] = extract_by_page(str(page['id']), 'photos')
        page['videos'] = extract_by_page(str(page['id']), 'videos')
    
    return fb_pages

