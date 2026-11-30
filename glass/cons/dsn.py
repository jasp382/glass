"""
Get DSN API keys
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


import json, os

def tw_key(allkeys: bool = True) -> list[dict] | dict:
    """
    Return the Twitter API keys stored in ``api-keys.json``.

    Parameters
    ----------
    allkeys : bool, default True
        If True, return every key set; otherwise only the first one.

    Returns
    -------
    list of dict or dict
        Key sets (``TWITTER`` entry of the file).
    """

    keys = json.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'api-keys.json'
    ), 'r'))

    if allkeys:
        return keys["TWITTER"]
    else:
        return keys["TWITTER"][0]


def search_words(group: str | list[str] | None = None) -> pd.DataFrame:
    """
    Return the search words stored in the ``ecgiwords.db`` SQLite database.

    Parameters
    ----------
    group : str or list of str, optional
        Keep only the words of these groups (``groups.design``).

    Returns
    -------
    pandas.DataFrame
        Columns ``fid`` and ``word``, ordered by ``fid``.
    """

    from glass.pys      import obj_to_lst
    from glass.sql.q import q_to_obj

    db = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'ecgiwords.db'
    )

    group = obj_to_lst(group)

    Q = "SELECT words.fid, words.word FROM words ORDER BY words.fid" if not group else (
        "SELECT words.fid, words.word FROM words "
        "INNER JOIN groups ON words.grpid = groups.fid "
        "WHERE {} "
        "ORDER BY words.fid"
    ).format(" OR ".join(["groups.design = '{}'".format(x) for x in group]))

    words = q_to_obj(db, Q, db_api='sqlite')

    return words

