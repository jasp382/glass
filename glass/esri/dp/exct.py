"""
Arcpy tools for information/data extraction
"""

from __future__ import annotations

import arcpy


def split_shp_by_two_attr(s: str, f1: str, f2: str, w: str) -> None:
    """
    Write one feature class per combination of values of two fields.

    Parameters
    ----------
    s : str
        Input.
    f1 : str
        First field.
    f2 : str
        Second field.
    w : str
        Output workspace.
    """
    
    from glass.esri.rd.shp import shp_to_lyr
    
    arcpy.env.workspace = w;
    lyr = shp_to_lyr(s)
    c = arcpy.SearchCursor(lyr); l = c.next(); dic = {}
    
    while l:
        f1v = l.getValue(f1)
        if f1v not in dic.keys():
            dic.update({l.getValue(f1): [l.getValue(f2)]})
        else:
            if l.getValue(f2) not in dic[f1v]:
                dic[f1v].append(l.getValue(f2))
        l = c.next()
    
    for v1 in dic.keys():
        for v2 in dic[v1]:
            """
            TODO: DECODE V1 AND V2 and DEL SPACES
            """
            nova_layer = f'{f1}_{str(v1)}_{f2}_{str(v2)}.shp'
            
            """
            TODO: Define SQL based on the type of the fields f1 and f2
            """
            expressao = '{f_1}=\'{v_1}\' AND {f_2}=\'{v_2}\''.format(
                f_1=f1, f_2=f2, v_1=str(v1), v_2=str(v2)
            )
            
            arcpy.Select_analysis(lyr, nova_layer, expressao)


def split_shp_based_on_comparation(shp: str, f1: str | list[str], f2: str | list[str], inEpsg: int, outWork: str) -> None:
    """
    Split features in two feature classes: equal values in ``f1`` and ``f2``
    (``shp_equal``) and different values (``shp_diff``).

    Parameters
    ----------
    shp : str
        Input.
    f1 : str or list of str
        First field(s).
    f2 : str or list of str
        Second field(s).
    inEpsg : int
        EPSG code.
    outWork : str
        Output workspace.

    Raises
    ------
    ValueError
        If the field lists are invalid or of different lengths.
    """
    
    import os
    from glass.esri.rd.shp import shp_to_lyr
    from glass.esri.prop.feat   import get_gtype
    from glass.esri.prop.cols    import lst_flds
    from glass.esri.dp.featcls import create_feat_class
    from glass.esri.tbl.col     import copy_fields
    
    f1 = [f1] if type(f1) == str else f1 if type(f1) == list else None
    
    f2 = [f2] if type(f2) == str else f2 if type(f2) == list else None
    
    if not f1 or not f2:
        raise ValueError('f1 and f2 values are not valid')
    
    if len(f1) != len(f2):
        raise ValueError('f1 and f2 should have the same length')
    
    arcpy.env.overwriteOutput = True
    
    # Create outputs
    inGeom = get_gtype(shp)
    equalShp = create_feat_class(os.path.join(
        outWork,
        f'{os.path.splitext(os.path.basename(shp))[0]}_equal{os.path.splitext(shp)[1]}'
    ), inGeom, inEpsg)

    equalLyr = shp_to_lyr(equalShp)
    
    difShp = create_feat_class(os.path.join(
        outWork,
        f'{os.path.splitext(os.path.basename(shp))[0]}_dif{os.path.splitext(shp)[1]}'
    ), inGeom, inEpsg)
    
    difLyr = shp_to_lyr(difShp)
    
    # Copy Fields
    inLyr = shp_to_lyr(shp)
    fields = lst_flds(inLyr)
    copy_fields(inLyr, equalLyr)
    copy_fields(inLyr, difLyr)
    
    # Read inputs and write in the outputs
    cursorRead  = arcpy.SearchCursor(inLyr)
    cursorEqual = arcpy.InsertCursor(equalLyr)
    cursorDif   = arcpy.InsertCursor(difLyr)
    
    line = cursorRead.next()
    while line:
        val_1 = [line.getValue(f) for f in f1]
        val_2 = [line.getValue(f) for f in f2]
        
        if val_1 == val_2:
            new_row = cursorEqual.newRow()
        
        else:
            new_row = cursorDif.newRow()
        
        new_row.Shape = line.Shape
        
        for field in fields:
            if field == 'FID' or field == 'Shape' or field == 'ID':
                continue
            
            new_row.setValue(field, line.getValue(field))
        
        if val_1 == val_2:
            cursorEqual.insertRow(new_row)
        
        else:
            cursorDif.insertRow(new_row)
            
        line = cursorRead.next()

