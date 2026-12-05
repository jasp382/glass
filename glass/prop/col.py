"""
Field (column) properties of vector files and mapping between Python,
pandas and OGR field types.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np
    import pandas as pd


from osgeo         import ogr
from glass.prop.df import drv_name

def map_fldCode_fldName(code: int | None = None, name: str | None = None) -> str | int | dict[int, str]:
    """
    Translate between OGR field type codes and names.

    Supported types: ``2`` Real, ``4`` String, ``12`` Integer64.

    Parameters
    ----------
    code : int, optional
        OGR field type code.
    name : str, optional
        OGR field type name.

    Returns
    -------
    str, int or dict
        The name for ``code``, the code for ``name``, or the full
        ``{code: name}`` map if neither is given.

    Raises
    ------
    ValueError
        If ``code`` or ``name`` is not in the map.
    """
    
    mapObj = {
        2  : 'Real',
        4  : 'String',
        12 : 'Integer64'
    }
    
    if code and not name:
        if code in mapObj:
            return mapObj[code]
        else:
            raise ValueError('Code not referenced')
    
    elif not code and name:
        if name in mapObj.values():
            for __code in mapObj:
                if str(name) == mapObj[__code]:
                    return __code
        
        else:
            raise ValueError('Name not referenced')
    
    elif not code and not name:
        return mapObj


def map_pyType_fldCode(pyObj: float | int | str) -> int:
    """
    Return the OGR field type code able to store a Python value.

    Parameters
    ----------
    pyObj : float, int or str
        Example value.

    Returns
    -------
    int
        ``2`` (Real) for float, ``12`` (Integer64) for int, ``4`` (String) for
        str.

    Raises
    ------
    ValueError
        For any other type.
    """
    
    if type(pyObj) == float:
        return 2
    elif type(pyObj) == int:
        return 12
    elif type(pyObj) == str:
        return 4
    else:
        raise ValueError((
            "Type of the given pyObj hasn't correspondence to a field code"
        ))


def pandas_map_ogrType(type_: str) -> int:
    """
    Return the OGR field type for a pandas dtype name.

    Parameters
    ----------
    type_ : str
        ``'int32'``, ``'int64'``, ``'float32'``, ``'float64'`` or ``'object'``.

    Returns
    -------
    int
        ``ogr.OFTInteger``, ``ogr.OFTReal`` or ``ogr.OFTString``.
    """
    __types = {
        'int32'   : ogr.OFTInteger,
        'int64'   : ogr.OFTInteger,
        'float32' : ogr.OFTReal,
        'float64' : ogr.OFTReal,
        'object'  : ogr.OFTString,
        'str'     : ogr.OFTString,  # pandas >= 3
        'string'  : ogr.OFTString
    }
    
    return __types[type_]

def ogrFieldsDefn_from_pandasdf(df: pd.DataFrame) -> dict[str, int]:
    """
    Return the OGR field type of every column of a DataFrame.

    Parameters
    ----------
    df : pandas.DataFrame
        Data whose dtypes are mapped with :func:`pandas_map_ogrType`.

    Returns
    -------
    dict of {str: int}
        Column name -> OGR field type.
    """
    
    typeCols = dict(df.dtypes)
    
    return {col : pandas_map_ogrType(
        str(typeCols[col])) for col in typeCols}

def ogr_list_fields_defn(shp: str | ogr.Layer) -> dict[str, dict[int, str]]:
    """
    List the fields of a vector file or OGR layer with their types.

    Parameters
    ----------
    shp : str or osgeo.ogr.Layer
        Path to a vector file (first layer is read) or an open layer.

    Returns
    -------
    dict
        ``{field_name: {type_code: type_name}}``.
    """
    
    if type(shp) == ogr.Layer:
        lyr = shp
        c   = 0
    
    else:
        data = ogr.GetDriverByName(
            drv_name(shp)).Open(shp, 0) 
        lyr = data.GetLayer()
        c   = 1
    
    defn = lyr.GetLayerDefn()
    
    fields = {}
    for i in range(0, defn.GetFieldCount()):
        fdefn = defn.GetFieldDefn(i)
        fieldType = fdefn.GetFieldTypeName(fdefn.GetType())
        
        fields[fdefn.name] = {fdefn.GetType(): fieldType}
    
    if c:
        del lyr
        data.Destroy()
    
    return fields


def lst_cols(shp: str) -> np.ndarray:
    """
    List the columns of a vector file (geometry column included).

    Parameters
    ----------
    shp : str
        Path to the file.

    Returns
    -------
    numpy.ndarray
        Column names.
    """

    from glass.rd.shp import shp_to_obj

    df = shp_to_obj(shp)

    cols = df.columns.values

    del df

    return cols

