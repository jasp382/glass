"""
Record Geometric Properties in some Table
"""

from __future__ import annotations

def geomattr_to_db(shp: str, attrCol: str | list[str], attr: str, geomType: str,
                   createCol: bool | None = None, unit: str | None = None, lyrN: int = 1,
                   ascmd: bool | None = None) -> None:
    """
    Write geometric attributes of the features of a GRASS GIS vector to its
    attribute table (``v.to.db``).

    Parameters
    ----------
    shp : str
        GRASS vector.
    attrCol : str or list of str
        Column(s) receiving the values (two or three for coordinates).
    attr : str
        ``v.to.db`` option: ``'area'``, ``'length'``, ``'perimeter'``,
        ``'compact'``, ``'fd'``, ``'coor'``, ``'start'``, ``'end'``,
        ``'count'``, ``'slope'``, ``'sinuous'``, ``'azimuth'``, ``'bbox'``,
        ``'sides'``, ``'query'``, ``'cat'``.
    geomType : str
        Feature type: ``'point'``, ``'line'``, ``'boundary'``, ``'centroid'``.
    createCol : bool, optional
        Create the columns (``DOUBLE PRECISION``) first.
    unit : str, optional
        Units, e.g. ``'meters'``, ``'kilometers'``, ``'hectares'``.
    lyrN : int, default 1
        Layer number.
    ascmd : bool, optional
        Run as a shell command instead of through ``pygrass``.
    """
    
    from glass.pys import obj_to_lst
    
    attrCol = obj_to_lst(attrCol)
    
    if createCol:
        from glass.tbl.col import add_fields
        
        for c in attrCol:
            add_fields(
                shp, {c : "DOUBLE PRECISION"},
                api="grass" if ascmd else "pygrass"
            ) 
    
    if not ascmd:
        from grass.pygrass.modules import Module
        
        vtodb = Module(
            "v.to.db", map=shp, type=geomType, layer=lyrN, option=attr,
            columns=",".join(attrCol) if attr != 'length' else attrCol[0],
            units=unit, run_=False, quiet=True, overwrite=True
        )
        
        vtodb()
    
    else:
        from glass.pys import execmd
        
        rcmd = execmd((
            "v.to.db map={} type={} layer={} option={} "
            "columns={} units={} --quiet --overwrite"
        ).format(
            shp, geomType, lyrN, attr,
            ",".join(attrCol) if attr != 'length' else attrCol[0],
            unit
        ))


def add_geomattr_to_sqldbTbl(sqdb: str, table: str, geom_attr: str, newTblName: str, newColName: str) -> str:
    """
    Create a SpatiaLite table with a geometric attribute computed by a SQL
    function (``ogr2ogr``).

    Parameters
    ----------
    sqdb : str
        SQLite/SpatiaLite file.
    table : str
        Input table (geometry column ``geometry``).
    geom_attr : str
        SQL function, e.g. ``'ST_Area'``.
    newTblName : str
        Output table.
    newColName : str
        Name of the new column.

    Returns
    -------
    str
        ``newTblName``.
    """
    
    from glass.pys import execmd
    
    cmd = (
        f"ogr2ogr -update -append -f \"SQLite\" {sqdb} -nln \"{newTblName}\" "
        f"-dialect sqlite -sql \"SELECT *, {geom_attr}(geometry) "
        f"AS {newColName} FROM {table}\" {sqdb}"
    )
    
    rcmd = execmd(cmd)
    
    return newTblName

