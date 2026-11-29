"""
Convert image files to and from Base64 strings.
"""

from __future__ import annotations

def img_to_str(img: str) -> str:
    """
    Encode an image file as a Base64 string.

    Parameters
    ----------
    img : str
        Image file.

    Returns
    -------
    str
        Base64 text (UTF-8).
    """

    from base64 import b64encode

    with open(img, 'rb') as imgb:
        base64_b = b64encode(imgb.read())

        base_s = base64_b.decode('utf-8')
    
    return base_s


def str_to_img(s: str | bytes, img: str) -> str:
    """
    Decode a Base64 string into an image file.

    Parameters
    ----------
    s : str or bytes
        Base64 data.
    img : str
        Output file.

    Returns
    -------
    str
        ``img``.
    """

    from base64 import b64decode

    img_data = b64decode(s)

    with open(img, 'wb') as i:
        i.write(img_data)
    
    return img

