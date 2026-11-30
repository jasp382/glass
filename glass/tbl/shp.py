"""
Compare tables Shape (number of columns and rows)
"""

from __future__ import annotations

import os
import pandas as pd

from glass.prop.df import is_shp
from glass.rd      import tbl_to_obj
from glass.rd.shp  import shp_to_obj
from glass.wt      import obj_to_tbl


def foldertbls_have_samerows(mfolder: str, tbl_a: str, tbl_b: str, out: str) -> str:
    """
    For each sub-folder, check whether two tables (or vector files) have the
    same number of rows.

    Parameters
    ----------
    mfolder : str
        Folder whose sub-folders are checked.
    tbl_a : str
        Name of the first file in each sub-folder.
    tbl_b : str
        Name of the second file.
    out : str
        Output table: ``folder``, ``ta_rows``, ``tb_rows``, ``status`` (1 if
        equal).

    Returns
    -------
    str
        ``out``.
    """

    from glass.pys.oss import lst_fld

    # List folders
    folders = lst_fld(mfolder)

    res = []
    for f in folders:
        # Check if table is geo or not
        a_is_shp = is_shp(os.path.join(f, tbl_a))
        b_is_shp = is_shp(os.path.join(f, tbl_b))
    
        # Open Tables
        dfa = shp_to_obj(
            os.path.join(f, tbl_a)
        ) if a_is_shp else tbl_to_obj(
            os.path.join(f, tbl_a)
        )
        dfb = shp_to_obj(
            os.path.join(f, tbl_b)
        ) if b_is_shp else tbl_to_obj(
            os.path.join(f, tbl_b)
        )
    
        # Get row number
        row_a = dfa.shape[0]
        row_b = dfb.shape[0]
    
        # Write result
        res.append([os.path.basename(f), row_a, row_b, 1 if row_a == row_b else 0])
    
    # Save result in an output table
    res_df = pd.DataFrame(res, columns=["folder", "ta_rows", "tb_rows", "status"])

    obj_to_tbl(res_df, out)

    return out


def tblsameid_have_samerows(fa: str, fb: str, faff: str, fbff: str, out: str) -> str:
    """
    Compare the number of rows of tables of two folders paired by the id at the
    end of their names (``name_<id>.ext``).

    Parameters
    ----------
    fa : str
        First folder.
    fb : str
        Second folder.
    faff : str
        Extension of the files in ``fa``.
    fbff : str
        Extension of the files in ``fb``.
    out : str
        Output table: ``shpa``, ``shpb``, ``ta_rows``, ``tb_rows``, ``status``.

    Returns
    -------
    str
        ``out``.
    """

    from glass.pys.oss import lst_ff

    # Get Files by id
    a_tbl = pd.DataFrame([{
        'aid'  : int(f.split('.')[0].split('_')[-1]),
        'atbl' : f
    } for f in lst_ff(
        fa, rfilename=True, file_format=faff
    )])

    # List tables in folder b
    b_tbl = pd.DataFrame([{
        'bid'  : int(f.split('.')[0].split('_')[-1]),
        'btbl' : f
    } for f in lst_ff(
        fb, rfilename=True, file_format=fbff
    )])

    # Join two dataframes
    jt = a_tbl.merge(b_tbl, how='inner', left_on='aid', right_on='bid')

    # Check number of rows of each table
    # Record result
    res = []
    for i, r in jt.iterrows():
        # Check if table is geo or not
        shpa = os.path.join(fa, r.atbl)
        shpb = os.path.join(fb, r.btbl)
    
        a_is_shp = is_shp(shpa)
        b_is_shp = is_shp(shpb)
    
        # Open Tables
        dfa = shp_to_obj(shpa) if a_is_shp else tbl_to_obj(shpa)
        dfb = shp_to_obj(shpb) if b_is_shp else tbl_to_obj(shpb)
    
        # Get row number
        row_a = dfa.shape[0]
        row_b = dfb.shape[0]
    
        # Write result
        res.append([
            os.path.basename(shpa), os.path.basename(shpb),
            row_a, row_b, 1 if row_a == row_b else 0
        ])
    
    # Export result to file
    res_df = pd.DataFrame(
        res, columns=["shpa", "shpb", "ta_rows", "tb_rows", "status"])

    obj_to_tbl(res_df, out)

    return out

