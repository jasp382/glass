"""
Colour conversions (RGB <-> hexadecimal).
"""

from __future__ import annotations

def hex_to_rgb(value: str) -> tuple[int, ...]:
    """
    Convert a hexadecimal colour into RGB components.

    Parameters
    ----------
    value : str
        Colour as ``'#rrggbb'`` (the ``#`` is optional).

    Returns
    -------
    tuple of int
        ``(red, green, blue)`` with values between 0 and 255.
    """
    value = value.lstrip('#')
    lv = len(value)
    return tuple(
        int(value[i:i + lv // 3], 16) for i in range(0, lv, lv // 3)
    )


def rgb_to_hex(red: int, green: int, blue: int) -> str:
    """
    Convert RGB components into a hexadecimal colour.

    Parameters
    ----------
    red, green, blue : int
        Colour components between 0 and 255.

    Returns
    -------
    str
        Colour as ``'#rrggbb'``.
    """
    return '#%02x%02x%02x' % (red, green, blue)


def idcolor_to_hex(rgbObj: tuple | list | dict | str) -> str:
    """
    Convert a colour given in several formats into hexadecimal.

    Parameters
    ----------
    rgbObj : tuple, list, dict or str
        Colour as ``(r, g, b)``, ``[r, g, b]``, a dict with keys ``R``, ``G``,
        ``B`` (upper or lower case) or a string that is already hexadecimal.

    Returns
    -------
    str
        Colour as ``'#rrggbb'`` (strings are returned unchanged).

    Raises
    ------
    ValueError
        If a dict lacks one of the R, G, B keys or ``rgbObj`` has another type.
    """
    
    if type(rgbObj) == tuple or type(rgbObj) == list:
        _hex = rgb_to_hex(rgbObj[0], rgbObj[1], rgbObj[2])
    
    elif type(rgbObj) == dict:
        R = 'R' if 'R' in rgbObj else 'r' if 'r' in rgbObj else \
            None
        G = 'G' if 'G' in rgbObj else 'g' if 'g' in rgbObj else \
            None
        B = 'B' if 'B' in rgbObj else 'b' if 'b' in rgbObj else \
            None
        
        if not R or not G or not B:
            raise ValueError(
                ('rgbObj Value is not valid'
                 'You are using a dict to specify the color related with'
                 'each attribute categorie, but you are not using R, G and B'
                 ' as keys. Please use a dict with the following structure: '
                    '{\'R\': 255, \'R\': 255, \'R\': 255}'
                )
            )
        else:
            _hex = rgb_to_hex(rgbObj[R], rgbObj[G], rgbObj[B])
    
    elif type(rgbObj) == str:
        _hex = rgbObj
    
    else:
        raise ValueError('rgbObj value is not valid')
    
    return _hex
