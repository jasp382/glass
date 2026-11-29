"""
Text encoding helpers.
"""

from __future__ import annotations

def str_to_ascii(__str: str) -> str:
    """
    Replace each character of a string by its Unicode code point.

    Parameters
    ----------
    __str : str
        Input string.

    Returns
    -------
    str
        Concatenated code points, e.g. ``'ab'`` -> ``'9798'``.
    """
    
    return ''.join(str(ord(c)) for c in __str)


def id_encodefile(file__: str) -> str | None:
    """
    Detect the character encoding of a text file with ``chardet``.

    Parameters
    ----------
    file__ : str
        Path to the text file.

    Returns
    -------
    str or None
        Encoding name (e.g. ``'utf-8'``, ``'ISO-8859-1'``), or ``None`` if it
        could not be detected.
    """
    
    from chardet.universaldetector import UniversalDetector
    
    detector = UniversalDetector()
    
    for l in open(file__):
        detector.feed(l)
        
        if detector.done:
            break
    
    detector.close()
    
    return detector.result['encoding']

