"""
Fields Properties
"""

from __future__ import annotations

import arcpy

def lst_flds(tbl: str) -> list[str]:
    """
    Field names of a table.

    Parameters
    ----------
    tbl : str
        Table or layer.

    Returns
    -------
    list of str
        Names.
    """
    
    return [str(f.name) for f in arcpy.ListFields(tbl)]


def get_geom_field(lyr: str) -> str:
    """
    Name of the shape field.

    Parameters
    ----------
    lyr : str
        Layer.

    Returns
    -------
    str
        Field name.
    """
    return arcpy.Describe(lyr).shapeFieldName

def type_fields(tbl: str, field: str | list[str] | None = None) -> dict[str, str] | str:
    """
    Field types of a table (``String``, ``Integer``, ``Double``,
    ``Geometry``...).

    Parameters
    ----------
    tbl : str
        Table.
    field : str or list of str, optional
        Only these fields.

    Returns
    -------
    dict or str
        Field -> type, or the type of a single field.
    """
    
    fields_type = {
        str(f.name) : str(f.type) for f in arcpy.ListFields(tbl)
    }
    
    if not field:
        return fields_type
    
    else:
        if type(field) == list:
            for fld in fields_type:
                if fld not in field:
                    del fields_type[fld]
            return fields_type
        
        elif type(field) == str or type(field) == unicode:
            return fields_type[field]