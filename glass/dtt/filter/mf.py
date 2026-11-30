"""
Apply several filters and save results in files 
"""

from __future__ import annotations

def exp_by_group_relfeat(shp: str, group_col: str, relfeat: str, relfeat_id: str, reltbl: str,
                         reltbl_sheet: str | int, group_fk: str, relfeat_fk: str,
                         out_folder: str, out_tbl: str) -> str:
    """
    For each group of features, write the group features and the features
    related to that group (through a relation table) to new files.

    Parameters
    ----------
    shp : str
        Vector file with the groups.
    group_col : str
        Group column.
    relfeat : str
        Vector file with the related features.
    relfeat_id : str
        Id of the related features.
    reltbl : str
        Relation table.
    reltbl_sheet : str or int
        Sheet of the relation table.
    group_fk : str
        Group column in the relation table.
    relfeat_fk : str
        Related-feature column in the relation table.
    out_folder : str
        Output folder (``lyr_<group>.shp`` and ``rel_<group>.shp``).
    out_tbl : str
        Output table listing the files of each group.

    Returns
    -------
    str
        ``out_tbl``.
    """

    import os
    import pandas       as pd
    from glass.rd       import tbl_to_obj
    from glass.wt       import obj_to_tbl
    from glass.rd.shp   import shp_to_obj
    from glass.wt.shp   import obj_to_shp
    from glass.prop.prj import shp_epsg

    epsg = shp_epsg(shp)

    # Open data
    shp_df = shp_to_obj(shp)
    rel_df = shp_to_obj(relfeat)

    # Get table with relations N-N
    nn_tbl = tbl_to_obj(reltbl, sheet=reltbl_sheet)

    # Relate relfeat with shp groups
    rel_df = rel_df.merge(
        nn_tbl, how='inner',
        left_on=relfeat_id, right_on=relfeat_fk
    )

    # List Groups
    grp_df = pd.DataFrame({
        'cnttemp' : shp_df.groupby([group_col])[group_col].agg('count')
    }).reset_index()

    ntbls = []
    # Filter and export
    for idx, row in grp_df.iterrows():
        # Get shp_df filter
        new_shp = shp_df[shp_df[group_col] == row[group_col]]

        # Get relfeat filter
        new_relf = rel_df[rel_df[group_fk] == row[group_col]]

        # Export
        shp_i = obj_to_shp(new_shp, 'geometry', epsg, os.path.join(
            out_folder, f'lyr_{row[group_col]}.shp'
        ))
        rel_i = obj_to_shp(new_relf, 'geometry', epsg, os.path.join(
            out_folder, f'rel_{row[group_col]}.shp'
        ))

        ntbls.append([row[group_col], shp_i, rel_i])
    
    ntbls = pd.DataFrame(ntbls, columns=['group_id', 'shp_i', 'rel_i'])

    obj_to_tbl(ntbls, out_tbl)
    
    return out_tbl

