"""
Transform Satellite Imagery
"""

from __future__ import annotations

def rgb_to_ihs(bred: str, bgreen: str, bblue: str, outbase: str) -> tuple[str, str, str]:
    """
    Convert red, green and blue rasters to intensity, hue and saturation
    (``i.rgb.his``).

    Parameters
    ----------
    bred : str
        Red GRASS raster.
    bgreen : str
        Green GRASS raster.
    bblue : str
        Blue GRASS raster.
    outbase : str
        Prefix of the outputs.

    Returns
    -------
    tuple of str
        (intensity, hue, saturation).
    """
    
    from grass.pygrass.modules import Module
    
    HUE        = "{}_hue".format(outbase)
    INTENSITY  = "{}_intensity".format(outbase)
    SATURATION = "{}_saturation".format(outbase)
    
    t = Module(
        "i.rgb.his", red=bred, green=bgreen, blue=bblue,
        hue=HUE, intensity=INTENSITY, saturation=SATURATION,
        overwrite=True, run_=False
    )
    
    t()
    
    return INTENSITY, HUE, SATURATION


def ihs_to_rgb(inte: str, hue: str, sat: str, outbase: str) -> None:
    """
    Convert intensity, hue and saturation rasters to red, green and blue
    (``i.his.rgb``).

    Parameters
    ----------
    inte : str
        Intensity GRASS raster.
    hue : str
        Hue GRASS raster.
    sat : str
        Saturation GRASS raster.
    outbase : str
        Prefix of the outputs.
    """
    
    from grass.pygrass.modules import Module
    
    RED   = "{}_red".format(outbase)
    GREEN = "{}_green".format(outbase)
    BLUE  = "{}_blue".format(outbase)
    
    t = Module(
        'i.his.rgb', hue=hue, intensity=inte, saturation=sat,
        red=RED, green=GREEN, blue=BLUE,
        overwrite=True, run_=False
    )

def ihs_pansharpen(red: str, green: str, blue: str, pancromatic: str, out: str) -> tuple[str, str, str]:
    """
    IHS pan-sharpening (``i.pansharpen method=ihs``).

    Parameters
    ----------
    red : str
        Red GRASS raster.
    green : str
        Green GRASS raster.
    blue : str
        Blue GRASS raster.
    pancromatic : str
        Panchromatic GRASS raster.
    out : str
        Prefix of the outputs.

    Returns
    -------
    tuple of str
        (``<out>_red``, ``<out>_green``, ``<out>_blue``).
    """
    
    from grass.pygrass.modules import Module
    
    t = Module(
        "i.pansharpen", red=red, green=green, blue=blue,
        pan=pancromatic, output=out, method="ihs"
    )
    
    t()
    
    return out + "_red", out + "_green", out + "_blue"
