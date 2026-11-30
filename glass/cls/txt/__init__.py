"""
Text Classification
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np
    import pandas as pd
    from sklearn.feature_extraction.text import TfidfVectorizer


import re

def osm_tokenizer(s: object) -> list[str]:
    """
    Split OSM tag text into lower-case tokens (separators ``= ; : / - . _ | ,``
    and spaces).

    Parameters
    ----------
    s : object
        Text.

    Returns
    -------
    list of str
        Tokens.
    """
    # divide por = ; : / - _ . , | e espaços ; retorna tokens lowercase
    tokens = re.split(r'[=\s;:/\-\._\|,]+', str(s))
    return [t.lower() for t in tokens if t]


def txt_to_num_representation(df: pd.DataFrame, txtCol: str, __lang: str, returnTfiDf: bool | None = None,
                              osm_use_case: bool | None = None) -> np.ndarray | tuple[np.ndarray, TfidfVectorizer]:
    """
    TF-IDF representation of a text column (unigrams and bigrams, sublinear TF,
    L2 norm, min_df 5).

    Parameters
    ----------
    df : pandas.DataFrame
        Data.
    txtCol : str
        Text column.
    __lang : str
        Stop-words language (e.g. ``'english'``).
    returnTfiDf : bool, optional
        Also return the fitted vectorizer.
    osm_use_case : bool, optional
        Use :func:`osm_tokenizer` and no stop words (OSM tags).

    Returns
    -------
    numpy.ndarray or tuple
        Features, or (features, vectorizer).
    """
    
    from sklearn.feature_extraction.text import TfidfVectorizer

    if not osm_use_case:
    
        tfidf = TfidfVectorizer(
            sublinear_tf=True, min_df=5,
            norm='l2', encoding='latin-1',
            ngram_range=(1,2), stop_words=__lang
        )
    
    else:
        tfidf = TfidfVectorizer(
            tokenizer=osm_tokenizer,
            ngram_range=(1, 2),
            min_df=2,
            max_df=0.95,
            sublinear_tf=True,
            use_idf=True,
            norm='l2',
            lowercase=True
        )
    
    features = tfidf.fit_transform(df[txtCol]).toarray()
    
    if returnTfiDf:
        return features, tfidf
    else:
        return features

