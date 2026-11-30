"""
Fields in OGR Layers
"""

from __future__ import annotations

from osgeo import ogr


def fields_to_lyr(lyr: ogr.Layer, fields: dict[str, int]) -> ogr.Layer:
    """
    Add fields to an OGR layer.

    Parameters
    ----------
    lyr : osgeo.ogr.Layer
        Layer (opened for writing).
    fields : dict of {str: int}
        Field name -> OGR type (``ogr.OFTReal``, ``ogr.OFTString``, ...).

    Returns
    -------
    osgeo.ogr.Layer
        ``lyr``.

    Raises
    ------
    ValueError
        If ``lyr`` is not an OGR layer.
    """

    if type(lyr) != ogr.Layer:
        raise ValueError('lyr must be a OGR Layer')

    for fld in fields:
        lyr.CreateField(ogr.FieldDefn(fld, fields[fld]))
    
    return lyr


def copy_flds(inLyr: ogr.Layer, outLyr: ogr.Layer, __filter: str | list[str] | None = None) -> None:
    """
    Copy field definitions from one OGR layer to another.

    Parameters
    ----------
    inLyr : osgeo.ogr.Layer
        Source layer.
    outLyr : osgeo.ogr.Layer
        Destination layer.
    __filter : str or list of str, optional
        Copy only these fields.
    """
    
    if __filter:
        __filter = [__filter] if type(__filter) != list else __filter
    
    inDefn = inLyr.GetLayerDefn()
    
    for i in range(0, inDefn.GetFieldCount()):
        fDefn = inDefn.GetFieldDefn(i)
        
        if __filter:
            if fDefn.name in __filter:
                outLyr.CreateField(fDefn)
            
            else:
                continue
        
        else:
            outLyr.CreateField(fDefn)
    
    del inDefn, fDefn

