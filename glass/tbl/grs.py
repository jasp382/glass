"""
GRASS GIS Tools for table management
"""

from __future__ import annotations

from glass.pys import execmd


def cols_calc(shp: str, col: str, v: str | int | float, onde: str | None = None, lyrN: int = 1,
              ascmd: bool | None = None, qcol: bool | None = None) -> None:
    """
    Update a column of the attribute table of a GRASS GIS vector
    (``v.db.update``).

    Parameters
    ----------
    shp : str
        GRASS vector.
    col : str
        Column to update.
    v : str, int or float
        New value, or an SQL expression with ``qcol``.
    onde : str, optional
        SQL condition (all rows if omitted).
    lyrN : int, default 1
        Layer number.
    ascmd : bool, optional
        Run as a shell command instead of through ``pygrass``.
    qcol : bool, optional
        If True, ``v`` is a column name or expression (``query_column``).
    """
    
    if not ascmd:
        from grass.pygrass.modules import Module

        if not qcol:
            fc = Module(
                'v.db.update', map=shp, column=col,
                value=str(v), where=onde,
                layer=lyrN, run_=False, quiet=True
            )
        else:
            fc = Module(
                'v.db.update', map=shp, column=col,
                query_column=v, where=onde,
                layer=lyrN, run_=False, quiet=True
            )
        fc()
    
    else:

        if not qcol:
            vqcol = f"value=\"{str(v)}\""
        
        else:
            vqcol = f"query_column=\"{v}\""
        
        if not onde:
            whr = ''
        
        else:
            whr = f' where={onde}'
        
        rcmd = execmd((
            f"v.db.update map={shp} column={col} "
            f"{vqcol}{whr} "
            f"layer={str(lyrN)} --quiet"
        ))


def add_table(shp: str, fields: str | None, lyrN: int = 1, asCMD: bool | None = None, keyp: str | None = None) -> None:
    """
    Create an attribute table for a GRASS GIS vector (``v.db.addtable``).

    Parameters
    ----------
    shp : str
        GRASS vector.
    fields : str or None
        Column definitions, e.g. ``'name varchar(20), area double precision'``.
    lyrN : int, default 1
        Layer number.
    asCMD : bool, optional
        Run as a shell command.
    keyp : str, optional
        Key column (``'cat'``).
    """
    
    if not asCMD:
        from grass.pygrass.modules import Module
        
        add = Module(
            "v.db.addtable", map=shp, columns=fields,
            key=keyp if keyp else 'cat',
            layer=lyrN, quiet=True
        )
    
    else:
        cols = '' if not fields else f' columns=\"{fields}\"'
        keyv = '' if not keyp else f' key={keyp}'
        
        rcmd = execmd((
            f"v.db.addtable map={shp}{keyv}"
            f"{cols} layer={str(lyrN)} --quiet"
        ))


def del_table(shp: str) -> None:
    """
    Drop the attribute table of a GRASS GIS vector (``v.db.droptable -f``).

    Parameters
    ----------
    shp : str
        GRASS vector.
    """
    
    from grass.pygrass.modules import Module
    
    deltable = Module(
        "v.db.droptable", map=shp, flags='f', run_=False, quiet=True
    )
    
    deltable()


def reset_table(table: str, new_flds: dict[str, str], values2write: dict[str, str | int | float],
                whr_fields: dict[str, str] | None = None) -> None:
    """
    Replace the attribute table of a GRASS GIS vector by a new one and fill it.

    Parameters
    ----------
    table : str
        GRASS vector.
    new_flds : dict of {str: str}
        Column -> SQL type.
    values2write : dict
        Column -> value.
    whr_fields : dict of {str: str}, optional
        Column -> SQL condition for its update (``<col> IS NULL`` by default).

    Raises
    ------
    ValueError
        If an argument is not a dict.
    """
    
    if type(new_flds) != dict:
        raise ValueError("new_flds must be a dict")
    
    if type(values2write) != dict:
        raise ValueError("values2write must be a dict")
    
    if whr_fields and type(whr_fields) != dict:
        raise ValueError("whr_fields must be a dict")
    
    del_table(table)
    add_table(table, ', '.join([
        f'{f} {new_flds[f]}' for f in new_flds
    ]))
    
    for f in values2write:
        cols_calc(
            table, f, values2write[f],
            f'{f} IS NULL' if not whr_fields else \
                f'{f} IS NULL' if f not in whr_fields else \
                whr_fields[f]
        )


def add_and_update(table: str, new_flds: dict[str, str], val_to_write: dict[str, str | int | float]) -> None:
    """
    Create an attribute table for a GRASS GIS vector and fill its columns.

    Parameters
    ----------
    table : str
        GRASS vector.
    new_flds : dict of {str: str}
        Column -> SQL type.
    val_to_write : dict
        Column -> value.

    Raises
    ------
    ValueError
        If an argument is not a dict.
    """
    
    if type(new_flds) != dict:
        raise ValueError("new_flds must be a dict")
    
    if type(val_to_write) != dict:
        raise ValueError("values2write must be a dict")
    
    add_table(table, ", ".join([
        f'{f} {new_flds[f]}' for f in new_flds
    ]))
    
    for fld in val_to_write:
        cols_calc(
            table, fld, val_to_write[fld],
            f"{fld} IS NULL", ascmd=None
        )
