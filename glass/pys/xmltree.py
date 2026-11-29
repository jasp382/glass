"""
Build and write XML trees from nested dicts (used, e.g., to write SLD files).

Element keys can be plain tag names (``'sld:Name'``) or tuples with the tag
followed by attribute name/value pairs (``('sld:CssParameter', 'name',
'fill')``). A tuple may also start with an integer, used only to keep keys
unique: ``(1, 'sld:Rule')``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import xml.etree.ElementTree as ETT


import xml.etree.cElementTree as ET


def get_subElement_def(node: ETT.Element, child: str | tuple) -> ETT.Element:
    """
    Create a sub-element of ``node`` from a key in the format described in the
    module docstring.

    Parameters
    ----------
    node : xml.etree.ElementTree.Element
        Parent element.
    child : str or tuple
        ``'tag'``, ``('tag', attr, value, ...)`` or
        ``(int, 'tag'[, attr, value, ...])``.

    Returns
    -------
    xml.etree.ElementTree.Element
        The new sub-element.
    """
    
    if type(child) == tuple:
        if type(child[0]) == int:
            if len(child) == 2:
                child_element = ET.SubElement(node, child[1])
            elif len(child) >= 4:
                child_element = ET.SubElement(
                    node, child[1],
                    {child[i] : child[i+1] for i in range(2, len(child), 2)}
                )
        
        else:
            child_element = ET.SubElement(
                node, child[0],
                {child[i] : child[i+1] for i in range(1, len(child), 2)}
            )
    
    else:
        child_element = ET.SubElement(node, child)
    
    return child_element


def add_subElements_recursevely(node_element: ETT.Element, node_name: str | tuple,
                                sub_elements: dict,
                                subElementsOrder: dict = {}) -> None:
    """
    Add the content of a nested dict as sub-elements of an element.

    Dict values that are dicts become child elements; other values become the
    element text.

    Parameters
    ----------
    node_element : xml.etree.ElementTree.Element
        Element that receives the children.
    node_name : str or tuple
        Key of ``node_element`` (used to look up ``subElementsOrder``).
    sub_elements : dict
        Children of ``node_element``.
    subElementsOrder : dict, default {}
        Optional order of the children: ``{node_name: [child_key, ...]}``.
    """
    if node_name in subElementsOrder:
        sub_elements_order = subElementsOrder[node_name]
    else:
        sub_elements_order = list(sub_elements.keys())
    
    for child in sub_elements_order:
        child_element = get_subElement_def(node_element, child)
        if type(sub_elements[child]) != dict:
            child_element.text = sub_elements[child]
        else:
            add_subElements_recursevely(
                child_element, child, sub_elements[child],
                subElementsOrder=subElementsOrder
            )
    
    
def write_xml_tree(nodes: dict, xml_file: str, nodes_order: dict = {}) -> str:
    """
    Write a nested dict as an XML file.

    Parameters
    ----------
    nodes : dict
        Tree with a single root key. Example::

            {'sld:Rule': {
                'sld:Name': 'rule22',
                'ogc:Filter': {'ogc:PropertyIsEqualTo': {
                    'ogc:PropertyName': 'code2006', 'ogc:Literal': '92000'}},
                'sld:PolygonSymbolizer': {'sld:Fill': {
                    ('sld:CssParameter', 'name', 'fill'): '#000000'}}
            }}

        produces ``<sld:Rule><sld:Name>rule22</sld:Name><ogc:Filter>...``.
    xml_file : str
        Output file (written in UTF-8).
    nodes_order : dict, default {}
        Optional order of children for each key:
        ``{node_key: [child_key, ...]}``.

    Returns
    -------
    str
        ``xml_file``.

    Raises
    ------
    ValueError
        If ``nodes`` has more than one root key.
    """
    
    # Count root nodes: only one is allowed
    if len(nodes.keys()) != 1:
        raise ValueError(
            'Only one root node is allowed when creating a xml tree')
    
    # Get root element identification
    root = list(nodes.keys())[0]
    
    if type(root) != tuple:
        root_element = ET.Element(root)
    else:
        root_element = ET.Element(
            root[0],
            {root[i]: root[i+1] for i in range(1, len(root), 2)}
        )
    
    add_subElements_recursevely(
        root_element, root, nodes[root], nodes_order
    )
    
    xml_tree = ET.ElementTree(root_element)
    xml_tree.write(xml_file, encoding='UTF-8')
    
    return xml_file

