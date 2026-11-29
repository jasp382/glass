"""
String helpers.
"""

from __future__ import annotations

def random_str(char_number: int, all_char: bool | None = None) -> str:
    """
    Generate a random string of letters and digits.

    Parameters
    ----------
    char_number : int
        Length of the string.
    all_char : bool, optional
        If True, punctuation characters are also used.

    Returns
    -------
    str
        Random string with ``char_number`` characters.
    """
    
    import random as r
    import string
    
    char = string.digits + string.ascii_letters
    if all_char:
        char += string.punctuation
    
    rnd = ''
    
    for i in range(char_number): rnd += r.choice(char)
    
    return rnd

