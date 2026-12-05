"""
Change colors in layout files
"""

from __future__ import annotations

def change_color_on_map(in_img: str, rgbs: dict[tuple[int, int, int], tuple[int, int, int]], outimg: str) -> str:
    """
    Replace colours in an image and save it to a new file (Pillow).

    Parameters
    ----------
    in_img : str
        Input image.
    rgbs : dict
        Old RGB tuple -> new RGB tuple.
    outimg : str
        Output image.

    Returns
    -------
    str
        ``outimg``.
    """
    
    import numpy
    from PIL import Image
    
    img = Image.open(in_img)
    
    imgArray = numpy.array(img)

    for rgb in rgbs:
        r1, g1, b1 = rgb
    
        red, green, blue = imgArray[:, :, 0], imgArray[:, :, 1], imgArray[:, :, 2]
        mask = (red == r1) & (green == g1) & (blue == b1)
    
        imgArray[:, :, :3][mask] = list(rgbs[rgb])
    
    outImg = Image.fromarray(imgArray)
    
    outImg.save(outimg)
    
    return outimg

