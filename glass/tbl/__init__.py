"""
GIS Table Support
"""

from __future__ import annotations

def category(inShp: str, outShp: str, useOption: str, LyrN: str = "1",
             geomType: str = "point,line,boundary,centroid,area,face,kernel",
             asCMD: bool | None = None) -> str:
    """
    Attach, copy, delete or report categories of the features of a GRASS GIS
    vector (``v.category``). Categories link features to attribute records and
    group features.

    Parameters
    ----------
    inShp : str
        Input GRASS vector.
    outShp : str
        Output GRASS vector.
    useOption : str
        ``v.category`` option: ``'add'``, ``'del'``, ``'chlayer'``, ``'sum'``,
        ``'transfer'``, ``'report'``, ``'print'``.
    LyrN : str, default "1"
        Layer number.
    geomType : str, optional
        Feature types to process.
    asCMD : bool, optional
        Run as a shell command instead of through ``pygrass``.

    Returns
    -------
    str
        ``outShp``.
    """
    
    if not asCMD:
        from grass.pygrass.modules import Module
    
        vcat = Module(
            "v.category", input=inShp, layer=LyrN, type=geomType,
            output=outShp, option=useOption, cat=1,
            overwrite=True, run_=False
        )
    
        vcat()
    
    else:
        from glass.pys import execmd
        
        rcmd = execmd((
            f"v.category input={inShp} layer={LyrN} "
            f"type={geomType} output={outShp} "
            f"option={useOption} cat=1 --overwrite --quiet"
        ))
    
    return outShp


def merge_tbls(folder: str, out_tbl: str, tbl_format: str = '.dbf') -> str:
    """
    Append all tables of a folder into one table file.

    Parameters
    ----------
    folder : str
        Folder.
    out_tbl : str
        Output table file.
    tbl_format : str, default '.dbf'
        Extension of the tables to read.

    Returns
    -------
    str
        ``out_tbl``.
    """

    from glass.pys.oss    import lst_ff
    from glass.rd         import tbl_to_obj
    from glass.wt         import obj_to_tbl
    from glass.dtt.mge.pd import merge_df

    tbls = lst_ff(folder, file_format=tbl_format)

    tbls_dfs = [tbl_to_obj(t) for t in tbls]

    out_df = merge_df(tbls_dfs)

    obj_to_tbl(out_df, out_tbl)

    return out_tbl

