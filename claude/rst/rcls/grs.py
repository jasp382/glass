"""
GRASS GIS Raster Reclassify Methods
"""

from __future__ import annotations

import os


def grs_rcls(inrst: str, rcls_rules: str, orst: str, as_cmd: bool | None = None) -> str:
    """
    Reclassify a GRASS GIS raster with a rules file (``r.reclass``).

    Parameters
    ----------
    inrst : str
        Input GRASS raster.
    rcls_rules : str
        Rules file.
    orst : str
        Output GRASS raster.
    as_cmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``orst``.
    """

    if not as_cmd:
        from grass.pygrass.modules import Module
        
        r = Module(
            'r.reclass', input=inrst, output=orst, rules=rcls_rules,
            overwrite=True, run_=False, quiet=True
        )
        
        r()
    
    else:
        from glass.pys import execmd

        rcmd = execmd((
            f"r.reclass input={inrst} output={orst} "
            f"rules={rcls_rules} --overwrite --quiet"
        ))

    return orst


def rcls_rules(dic: dict, out_rules: str) -> str:
    """
    Write an ``r.reclass`` rules file from a dict (tuple keys become ``a thru
    b`` intervals).

    Parameters
    ----------
    dic : dict
        Old value or interval tuple -> new value.
    out_rules : str
        Output ``.txt`` file.

    Returns
    -------
    str
        Rules file.
    """

    if os.path.splitext(out_rules)[1] != '.txt':
        out_rules = os.path.splitext(out_rules)[0] + '.txt'
    
    with open(out_rules, 'w') as txt:
        for k in dic:
            if type(k) == tuple:
                thru = [
                    f'{str(k[i-1])} thru {str(k[i])}'
                    for i in range(1, len(k), 2)
                ]

                txt.write(f'{"  ".join(thru)}  = {str(dic[k])}\n')
            
            else:
                txt.write(f'{str(k)}  = {str(dic[k])}\n')

    return out_rules


def interval_rules(dic: dict, out_rules: str) -> str:
    """
    Write an ``r.reclass`` rules file converting intervals into new values.

    Parameters
    ----------
    dic : dict
        (lower, upper) -> new value.
    out_rules : str
        Output ``.txt`` file.

    Returns
    -------
    str
        Rules file.
    """
    
    if os.path.splitext(out_rules)[1] != '.txt':
        out_rules = os.path.splitext(out_rules)[0] + '.txt'
    
    with open(out_rules, 'w') as txt:
        for nv in dic:
            thru = [
                f'{str(nv[i-1])} thru {str(nv[i])}'
            for i in range(1, len(nv), 2)]

            txt.write(f'{"  ".join(thru)}  = {str(dic[nv])}\n')
        
        txt.close()
    
    return out_rules


def category_rules(dic: dict, out_rules: str) -> str:
    """
    Write an ``r.reclass`` rules file converting categories into new values.

    Parameters
    ----------
    dic : dict
        Old value -> new value.
    out_rules : str
        Output ``.txt`` file.

    Returns
    -------
    str
        Rules file.
    """
    
    if os.path.splitext(out_rules)[1] != '.txt':
        out_rules = os.path.splitext(out_rules)[0] + '.txt'
    
    with open(out_rules, 'w') as txt:
        for k in dic:
            txt.write(
                '{n}  = {o}\n'.format(o=str(dic[k]), n=str(k))
            )
        
        txt.close()
    
    return out_rules


def onlydata_rules(orules: str, mindata: int = 1, maxdata: int = 66000) -> str:
    """
    Write rules that set data cells to 0 and everything else to null.

    Parameters
    ----------
    orules : str
        Output rules file.
    mindata : int, default 1
        Lowest data value.
    maxdata : int, default 66000
        Highest data value.

    Returns
    -------
    str
        ``orules``.
    """

    with open(orules, 'w') as txt:
        txt.write(f'{str(mindata)} thru {str(maxdata)} = 1\n')
        txt.write('*    = NULL\n')
        txt.write('end')
    
    return orules


def set_null(rst: str, value: int | float | str, ascmd: bool | None = None) -> None:
    """
    Set cells with a value (or range) to null (``r.null setnull``).

    Parameters
    ----------
    rst : str
        GRASS raster (changed in place).
    value : int, float or str
        Value or range.
    ascmd : bool, optional
        Run as a shell command.
    """
    
    if not ascmd:
        from grass.pygrass.modules import Module
        
        m = Module(
            'r.null', map=rst, setnull=value, run_=False, quiet=True
        )
        
        m()
    
    else:
        from glass.pys import execmd
        
        rcmd = execmd(f"r.null map={rst} setnull={value} --quiet")


def null_to_value(rst: str, value: int | float, as_cmd: bool | None = None) -> None:
    """
    Give a value to the null cells (``r.null null``).

    Parameters
    ----------
    rst : str
        GRASS raster (changed in place).
    value : int or float
        Value.
    as_cmd : bool, optional
        Run as a shell command.
    """
    
    if not as_cmd:
        from grass.pygrass.modules import Module
        
        m = Module(
            'r.null', map=rst, null=value, run_=False, quiet=True
        )
        m()
    
    else:
        from glass.pys import execmd
        
        rcmd = execmd(f"r.null map={rst} null={value} --quiet")

