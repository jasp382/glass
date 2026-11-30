"""
Table Joins
"""

from __future__ import annotations

import arcpy

from glass.pys import obj_to_lst


def join_table(inshp: str, jshp: str, pk: str, fk: str, cols: str | list[str] | None = None) -> str:
    """
    Permanently join fields of another table (``JoinField``).

    Parameters
    ----------
    inshp : str
        Input table.
    jshp : str
        Join table.
    pk : str
        Key of the input.
    fk : str
        Key of the join table.
    cols : str or list of str, optional
        Fields to add (all by default).

    Returns
    -------
    str
        Updated table.
    """

    cols = obj_to_lst(cols)

    cols = "" if not cols else cols

    res = arcpy.management.JoinField(
        in_data=inshp, in_field=pk,
        join_table=jshp, join_field=fk,
        fields=cols
    )[0]

    return res



def join_table_with_tables(table: str, idTable: str, join_tables: dict[str, str], join_fields: dict | None = None) -> None:
    """
    Join several tables to one table.

    Parameters
    ----------
    table : str
        Input table.
    idTable : str
        Key of the input.
    join_tables : dict of {str: str}
        Join table -> its key.
    join_fields : dict, optional
        Join table -> field(s) to add.
    """
    
    
    for tbl in join_tables:
        if join_fields:
            if tbl in join_fields:
                fld_to_join = obj_to_lst(join_fields[tbl])
            else:
                fld_to_join = ""
        else:
            fld_to_join = ""
        
        join_table(
            table, idTable, tbl, join_tables[tbl],
            fld_to_f_tbl=fld_to_join
        )



def spatial_join(inShp: str, joinShp: str, outShp: str, attr: str | list[str] | None = None) -> str:
    """
    One-to-one spatial join by intersection (``SpatialJoin``).

    Parameters
    ----------
    inShp : str
        Target features.
    joinShp : str
        Join features.
    outShp : str
        Output.
    attr : str or list of str, optional
        Field mappings.

    Returns
    -------
    str
        ``outShp``.
    """
    
    import os
    from glass.pys import obj_to_lst
    
    attr = obj_to_lst(attr)
    
    if attr:
        _shp = os.path.splitext(os.path.basename(joinShp))[0]
        ATTR = [(
            f"{x} \"{x}\" true true false 30 Text 0 0 ,"
            f"First,#,{_shp},{x},-1,-1"
        ) for x in attr]
    
    else:
        ATTR = ""
    
    arcpy.SpatialJoin_analysis(
        inShp, joinShp, outShp, "JOIN_ONE_TO_ONE", "KEEP_ALL",
        ";".join(ATTR), "INTERSECT", "", ""
    )
    
    return outShp

