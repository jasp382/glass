"""
Local Tools
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


import os


def grs_combine(inRst: list[str], outRst: str, api: str = "pygrass") -> str:
    """
    Combine GRASS GIS rasters (``r.cross -z``).

    Parameters
    ----------
    inRst : list of str
        GRASS rasters.
    outRst : str
        Output GRASS raster.
    api : str, default "pygrass"
        ``'pygrass'`` or ``'grass'``.

    Returns
    -------
    str
        ``outRst``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """
    
    if api == 'pygrass':
        from grass.pygrass.modules import Module
    
        c = Module(
            "r.cross", input=inRst, output=outRst, flags='z',
            overwrite=True, run_=False, quiet=True
        )
    
        c()
    
    elif api == "grass":
        from glass.pys import execmd
        
        rcmd = execmd((
            f"r.cross input={','.join(inRst)} output={outRst} "
            "-z --overwrite --quiet"
        ))
    
    else:
        raise ValueError(f"API {api} is not available")
    
    return outRst



def combine_report_to_df(crst: str, cols_name: list[str], otxt: str | None = None) -> pd.DataFrame:
    """
    Read the category report of a combined raster into a DataFrame (one column
    per input raster).

    Parameters
    ----------
    crst : str
        Combined GRASS raster.
    cols_name : list of str
        Column names: output value followed by one per input raster.
    otxt : str, optional
        Report text file.

    Returns
    -------
    pandas.DataFrame
        Combination table.
    """

    import pandas as pd
    from glass.prop.rst import raster_report
    

    # Get Raster Report
    report = raster_report(
        crst,
        otxt if otxt else os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            f'{crst}_report.txt'
        )
    )

    tbl, c = [], 0

    otxt = open(report, 'r')

    for l in otxt.readlines():
        try:
            if c >= 4:
                row = []

                pl = l.split('|')

                rval = pl[1]

                if rval == '*':
                    continue

                row.append(int(rval))

                cats = pl[2].split('; ')

                for cat in cats:
                    _cat = cat.split(' ')[1]

                    row.append(int(_cat))
                
                tbl.append(row)
            
            c += 1
        
        except: break
    
    odf = pd.DataFrame(tbl, columns=['value'] + cols_name)

    return odf


def combine_table(cmbrst: str, cols: list[str], otbl: str, out_txt: str | None = None) -> str:
    """
    Write the combination table of a combined raster to a file.

    Parameters
    ----------
    cmbrst : str
        Combined GRASS raster.
    cols : list of str
        Column names.
    otbl : str
        Output table.
    out_txt : str, optional
        Report text file.

    Returns
    -------
    str
        ``otbl``.
    """

    from glass.wt import obj_to_tbl

    df = combine_report_to_df(cmbrst, cols, otxt=out_txt)

    obj_to_tbl(df, otbl)

    return otbl

