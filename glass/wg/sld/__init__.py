"""
Write SLD with Python
"""

from __future__ import annotations

from glass.pys.xmltree      import write_xml_tree


def write_sld(attr_name: str, attr_colors: list[dict] | str, mapAttrKeys: dict[str, str], sld_path: str,
              geometry: str | None = None, DATA: str = 'CATEGORICAL') -> str:
    """
    Write an SLD style for polygons or lines from a table of categories or
    intervals and colours.

    Parameters
    ----------
    attr_name : str
        Layer attribute used for the classes.
    attr_colors : list of dict or str
        Styles per category/interval, or a ``.json``, ``.xlsx`` or ``.dbf`` file
        with them.
    mapAttrKeys : dict of {str: str}
        Meaning -> key in ``attr_colors``: ``r``, ``g``, ``b``, ``hex``,
        ``interval_min``, ``interval_max``, ``stroke_hex``,
        ``stroke_r``/``g``/``b``, ``width``, ``opacity``, ``category``.
    sld_path : str
        Output SLD.
    geometry : str, optional
        ``'Polygon'`` (default) or ``'Line'``.
    DATA : str, default 'CATEGORICAL'
        ``'CATEGORICAL'`` or ``'QUANTITATIVE'``.

    Returns
    -------
    str
        ``sld_path``.

    Raises
    ------
    ValueError
        If ``DATA`` or the colour file is invalid.
    """

    import os
    from glass.pys.oss      import fprop
    from glass.wg.sld.rules import get_categorical_rules
    from glass.wg.sld.rules import get_quantitative_rules
    
    if DATA != 'CATEGORICAL' and DATA != 'QUANTITATIVE':
        raise ValueError(
            'DATA should has the value CATEGORICAL or QUANTITATIVE'
        )
    
    if type(attr_colors) != list:
        if os.path.exists(attr_colors):
            ff = fprop(attr_colors, 'ff')
            
            if ff == '.json':
                import json
                
                attr_colors = json.load(open(attr_colors, 'r'))
            
            elif ff == '.xlsx' or ff == '.xls':
                from glass.rd import tbl_to_obj                
                attr_colors = tbl_to_obj(
                    attr_colors, sheet=0, useFirstColAsIndex=None, output='array'
                )
            
            elif ff == '.dbf':
                from glass.rd import tbl_to_obj
                
                attr_colors = tbl_to_obj(attr_colors, output='array')
            
            else:
                raise ValueError('Your file is not a json or a xls')
        else:
            raise ValueError((
                'ERROR in argument attribute_value_colors: '
                'You need to define a list or give a valid path to a json '
                'file or to a xls file'
            ))

    GEOMETRY = str(geometry) if geometry else 'Polygon'

    # Create Feature Type Style RULES
    sldRules = get_categorical_rules(
        attr_colors, attr_name, GEOMETRY, mapAttrKeys
    ) if DATA == 'CATEGORICAL' else get_quantitative_rules(
        attr_colors, attr_name, GEOMETRY, mapAttrKeys
    ) if DATA == 'QUANTITATIVE' else None

    # SLD Basic structure
    xml_sld_root = (
        'sld:StyledLayerDescriptor', 'xmlns', 'http://www.opengis.net/sld',
        'xmlns:sld', 'http://www.opengis.net/sld',
        'xmlns:gml', 'http://www.opengis.net/gml',
        'xmlns:ogc', 'http://www.opengis.net/ogc',
        'version', '1.0.0'
    )

    sld = {
        xml_sld_root: {
            'sld:UserLayer' : {
                'sld:LayerFeatureConstraints': {
                    'sld:FeatureTypeConstraint': ''
                },
                'sld:UserStyle': {
                    'sld:Name' : 'Default Styler',
                    'sld:IsDefault': '1',
                    'sld:FeatureTypeStyle': {
                        'sld:Name': 'group 0',
                        'sld:FeatureTypeName': 'Feature',
                        (1, 'sld:SemanticTypeIdentifier'): 'generic:geometry',
                        (2, 'sld:SemanticTypeIdentifier'): 'colorbrewer:unique:corinne'
                    }
                }
            }
        }
    }

    sld_order = {
        xml_sld_root : ['sld:UserLayer'],
        'sld:UserLayer' : ['sld:LayerFeatureConstraints', 'sld:UserStyle'],
        'sld:UserStyle' : ['sld:Name', 'sld:IsDefault', 'sld:FeatureTypeStyle'],
        'sld:FeatureTypeStyle' : ['sld:Name', 'sld:FeatureTypeName',
                                  (1, 'sld:SemanticTypeIdentifier'),
                                  (2, 'sld:SemanticTypeIdentifier')],
        'ogc:PropertyIsEqualTo' : ['ogc:PropertyName', 'ogc:Literal'],
        'ogc:And' : ['ogc:PropertyIsLessThanOrEqualTo', 'ogc:PropertyIsGreaterThan'],
        'ogc:PropertyIsLessThanOrEqualTo' : ['ogc:PropertyName', 'ogc:Literal'],
        'ogc:PropertyIsGreaterThan' : ['ogc:PropertyName', 'ogc:Literal'],
        'sld:Fill': [
            ('sld:CssParameter', 'name', 'fill'),
            ('sld:CssParameter', 'name', 'fill-opacity')
        ]
    }

    sld[xml_sld_root]['sld:UserLayer']['sld:UserStyle']['sld:FeatureTypeStyle'].update(sldRules)

    symbolizer = 'sld:PolygonSymbolizer' if GEOMETRY == 'Polygon' \
        else 'sld:LineSymbolizer' if GEOMETRY == 'Line' \
        else 'sld:PolygonSimbolizer'

    for i in range(len(sldRules.keys())):
        sld_order['sld:FeatureTypeStyle'].append((i+1, 'sld:Rule'))
        sld_order[(i+1, 'sld:Rule')] = [
            'sld:Name', 'sld:Title', 'ogc:Filter', symbolizer
        ]
    
    if GEOMETRY == 'Polygon':
        for i in range(len(sldRules.keys())):
            sld_order['sld:PolygonSymbolizer'] = ['sld:Fill', 'sld:Stroke']

    write_xml_tree(sld, sld_path, nodes_order=sld_order)

    return sld_path


def write_raster_sld(attrProp: dict, outSld: str, dataType: str = "CATEGORICAL") -> str:
    """
    Write an SLD colour map for a raster.

    Parameters
    ----------
    attrProp : dict
        Raster value -> ``{'COLOR': hex or (r, g, b), 'LABEL': label}``.
    outSld : str
        Output SLD.
    dataType : str, default "CATEGORICAL"
        ``'CATEGORICAL'`` (values) or ``'FLOATING'`` (ramp).

    Returns
    -------
    str
        ``outSld``.
    """
    
    from glass.pys.clr import rgb_to_hex
    from glass.pys.xmltree import write_xml_tree
    
    # SLD Basic Structure
    sldRoot = (
        'sld:StyledLayerDescriptor', 'xmlns', 'http://www.opengis.net/sld',
        'xmlns:sld', 'http://www.opengis.net/sld',
        'xmlns:gml', 'http://www.opengis.net/gml',
        'xmlns:ogc', 'http://www.opengis.net/ogc',
        'version', '1.0.0'
    )
    
    # Create a propor dict with style options for every value
    attrStyleOptions = {}
    RASTER_VALUES = list(attrProp.keys())
    RASTER_VALUES.sort()
    rules_Order = []
    i = 1
    for k in RASTER_VALUES:
        # Get Color Value
        if type(attrProp[k]["COLOR"]) == list or type(attrProp[k]["COLOR"]) == tuple:
            r, g, b = attrProp[k]["COLOR"]
            hex_color = rgb_to_hex(r, g, b)
        else:
            hex_color = str(attrProp[k]["COLOR"])
        
        # Get Opacity Value
        if "OPACITY" in attrProp[k]:
            opacity = str(attrProp[k]["OPACITY"])
        else:
            opacity = "1.0"
        
        so =  (
            "sld:ColorMapEntry", "color", hex_color,
            "opacity", opacity, "quantity", str(k),
            "label", str(attrProp[k]["LABEL"])
        )
        attrStyleOptions[so] = ''
        rules_Order.append(so)
        i += 1
    
    # Get Type of Color Ramp
    TYPE_PALETE = 'ramp' if dataType == "FLOATING" else 'values' 
    
    # Create SLD Tree
    sldTree = {
        sldRoot : {
            'sld:UserLayer' : {
                'sld:LayerFeatureConstraints': {
                    'sld:FeatureTypeConstraint': ''
                },
                'sld:UserStyle' : {
                    'sld:Name'      : 'Default Styler',
                    'sld:IsDefault' : '1',
                    'sld:FeatureTypeStyle': {
                        'sld:Rule' : {
                            'sld:RasterSymbolizer' : {
                                ('sld:ColorMap', 'type', TYPE_PALETE) : attrStyleOptions
                            }
                        }
                    }
                }
            }
        }
    }
    
    sldOrder = {
        sldRoot         : ['sld:UserLayer'],
        'sld:UserLayer' : ['sld:LayerFeatureConstraints', 'sld:UserStyle'],
        'sld:UserStyle' : ['sld:Name', 'sld:IsDefault', 'sld:FeatureTypeStyle'],
        ('sld:ColorMap', 'type', TYPE_PALETE)  : rules_Order
    }
    # Write SLD file
    write_xml_tree(sldTree, outSld, nodes_order=sldOrder)
    
    return outSld


def write_composite_sld(red: int, green: int, blue: int, outSld: str) -> str:
    """
    Write an SLD that combines three raster bands into an RGB composite.

    Parameters
    ----------
    red : int
        Band for red.
    green : int
        Band for green.
    blue : int
        Band for blue.
    outSld : str
        Output SLD.

    Returns
    -------
    str
        ``outSld``.
    """

    # SLD Basic Structure
    sldRoot = (
        "sld:StyledLayerDescriptor",
        "xmlns", "http://www.opengis.net/sld",
        "xmlns:sld", "http://www.opengis.net/sld",
        "xmlns:gml", "http://www.opengis.net/gml",
        "xmlns:ogc", "http://www.opengis.net/ogc",
        "version", "1.0.0",
    )

    # Create SLD Tree
    sldTree = {
        sldRoot: {
            "sld:NamedLayer": {
                "sld:Name": "Default Styler",
                "sld:UserStyle": {
                    "sld:Name": "Default Styler",
                    "sld:IsDefault": "1",
                    "sld:FeatureTypeStyle": {
                        "sld:Rule": {
                            "sld:RasterSymbolizer": {
                                "ChannelSelection": {
                                    "RedChannel": {"SourceChannelName": str(red)},
                                    "GreenChannel": {"SourceChannelName": str(green)},
                                    "BlueChannel": {"SourceChannelName": str(blue)},
                                }
                            }
                        }
                    },
                },
            }
        }
    }

    sldOrder = {
        sldRoot                : ["sld:NamedLayer"],
        "sld:NamedLayer"       : ["sld:Name", "sld:UserStyle"],
        "sld:UserStyle"        : ["sld:Name", "sld:IsDefault", "sld:FeatureTypeStyle"],
        "sld:FeatureTypeStyle" : ["sld:Rule"],
        "sld:Rule"             : ["sld:RasterSymbolizer"],
        "sld:RasterSymbolizer" : ["ChannelSelection"],
        "ChannelSelection"     : ["RedChannel", "GreenChannel", "BlueChannel"],
        "RedChannel"           : ["SourceChannelName"],
        "GreenChannel"         : ["SourceChannelName"],
        "BlueChannel"          : ["SourceChannelName"],
    }

    # Write SLD file
    write_xml_tree(sldTree, outSld, nodes_order=sldOrder)

    return outSld



def random_sld(shp: str, col: str, out_sld: str, geom: str = 'Polygon') -> str:
    """
    Write a categorical SLD with a random colour for each value of a column.

    Parameters
    ----------
    shp : str
        Vector file.
    col : str
        Column.
    out_sld : str
        Output SLD.
    geom : str, default 'Polygon'
        ``'Polygon'`` or ``'Line'``.

    Returns
    -------
    str
        ``out_sld``.
    """

    import numpy as np
    import random

    from glass.pys.clr import rgb_to_hex
    from glass.rd.shp import shp_to_obj

    df = shp_to_obj(shp)

    val = list(np.unique(df[col]))

    symb = [{
        'cat' : v, 
        'color' : rgb_to_hex(
            random.randrange(255),
            random.randrange(255), random.randrange(255)
        ),
        'opacity' : 0.95, 'stroke_h' : '#000000'
    } for v in val]

    ATTR_COLS = {
        'hex' : 'color', 'category' : 'cat',
        'opacity' : 'opacity', 'stroke_hex' : 'stroke_h'
    }

    write_sld(
        col, symb, ATTR_COLS, out_sld,
        geometry=geom, DATA="CATEGORICAL"
    )

    return out_sld

