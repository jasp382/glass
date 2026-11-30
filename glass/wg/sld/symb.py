"""
Symbolizer for Geometries
"""

from __future__ import annotations

def get_sld_geom_symbolizer(geom: str, color: str, opacity: str | float | None = None, polyStroke: str | None = None,
                            strokeWidth: str | float | None = None) -> dict:
    """
    SLD symbolizer for polygons or lines.

    Parameters
    ----------
    geom : str
        ``'Polygon'`` or ``'Line'``.
    color : str
        Fill (polygon) or stroke (line) colour (hex).
    opacity : str or float, optional
        Opacity.
    polyStroke : str, optional
        Polygon outline colour.
    strokeWidth : str or float, optional
        Stroke width.

    Returns
    -------
    dict
        Symbolizer tree.

    Raises
    ------
    ValueError
        If ``geom`` is invalid.
    """
    
    if geom == 'Polygon':
        symbolizer = {'sld:PolygonSymbolizer' : {}}
        if opacity:
            symbolizer['sld:PolygonSymbolizer']['sld:Fill'] = {
                ('sld:CssParameter', 'name', 'fill'): str(color),
                ('sld:CssParameter', 'name', 'fill-opacity'): str(opacity)
            }
        
        else:
            symbolizer['sld:PolygonSymbolizer']['sld:Fill'] = {
                ('sld:CssParameter', 'name', 'fill'): str(color)
            }
        
        if polyStroke:
            width = '1' if not strokeWidth else str(strokeWidth)
            symbolizer['sld:PolygonSymbolizer']['sld:Stroke'] = {
                ('sld:CssParameter', 'name', 'stroke') : str(polyStroke),
                ('sld:CssParameter', 'name', 'stroke-width') : width
            }
        
        return symbolizer
    
    elif geom == 'Line':
        return {
            'sld:LineSymbolizer' : {
                'sld:Stroke' : {
                    ('sld:CssParameter', 'name', 'stroke') : str(color)
                }
            }
        }
    
    else:
        raise ValueError('Given geometry is not valid')

