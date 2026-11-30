"""
Sampling SQL Tools
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd



def split_fishnetcells_in_four(db: str, table: str, cols: dict[str, str], geom: str, epsg: int, last_id: int,
                               outpk: str, pkorder: str, outshp: str | None = None, whr: str | None = None,
                               valascol: dict[str, str] | None = None) -> str | gpd.GeoDataFrame:
    """
    Split each fishnet cell into four quadrants (PostGIS).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    table : str
        Fishnet table.
    cols : dict of {str: str}
        Input column -> output name.
    geom : str
        Geometry column.
    epsg : int
        EPSG code.
    last_id : int
        Offset added to the new ids.
    outpk : str
        Output id column.
    pkorder : str
        Key of ``cols`` used to order the new ids.
    outshp : str, optional
        Output file; a GeoDataFrame is returned if omitted.
    whr : str, optional
        SQL condition.
    valascol : dict of {str: str}, optional
        Extra output columns: name -> constant/expression.

    Returns
    -------
    str or geopandas.GeoDataFrame
        Output file or new cells.
    """

    from glass.sql.q import q_to_obj
    from glass.wt.shp import df_to_shp

    _cols = list(cols.keys())
    _whr = f' WHERE {whr}' if whr else ""

    val_as_col = "" if not valascol else ", ".join([f'{valascol[v]} AS {v}' for v in valascol]) + ', '

    fq = (
        f"SELECT {', '.join([f'{table}.{c}' for c in _cols])}, "
        f"ST_XMin({geom}) AS xleft, ST_XMax({geom}) AS xright, "
        f"ST_YMin({geom}) AS ybottom, ST_YMax({geom}) AS ytop, "
        f"(ST_XMax({geom}) - ST_XMin({geom})) / 2 AS xwidth, "
        f"(ST_YMax({geom}) - ST_YMin({geom})) / 2 AS yheight "
        f"FROM {table}{_whr}"
    )

    q = (
        f"SELECT {', '.join([f'foo.{c}' for c in _cols])}, "
        "ST_SetSRID(ST_Collect(ARRAY["
            "ST_MakePolygon(ST_MakeLine(ARRAY["
                "ST_MakePoint(xleft, ytop), "
            	"ST_MakePoint(xleft, ytop - yheight), "
            	"ST_MakePoint(xleft + xwidth, ytop - yheight), "
            	"ST_MakePoint(xleft + xwidth, ytop), "
            	"ST_MakePoint(xleft, ytop)"
            "])), "
            "ST_MakePolygon(ST_MakeLine(ARRAY["
            	"ST_MakePoint(xleft + xwidth, ytop),"
            	"ST_MakePoint(xleft + xwidth, ytop - yheight), "
            	"ST_MakePoint(xright, ytop - yheight), "
            	"ST_MakePoint(xright, ytop), "
            	"ST_MakePoint(xleft + xwidth, ytop)"
            "])),"
            "ST_MakePolygon(ST_MakeLine(ARRAY["
            	"ST_MakePoint(xleft, ytop - yheight), "
            	"ST_MakePoint(xleft, ybottom), "
            	"ST_MakePoint(xleft + xwidth, ybottom), "
            	"ST_MakePoint(xleft + xwidth, ytop - yheight), "
            	"ST_MakePoint(xleft, ytop - yheight)"
            "])), "
            "ST_MakePolygon(ST_MakeLine(ARRAY["
            	"ST_MakePoint(xleft + xwidth, ytop - yheight), "
            	"ST_MakePoint(xleft + xwidth, ybottom), "
            	"ST_MakePoint(xright, ybottom), "
            	"ST_MakePoint(xright, ytop - yheight), "
            	"ST_MakePoint(xleft + xwidth, ytop - yheight)"
            "]))"
        f"]), {str(epsg)}) AS {geom} "
        f"FROM ({fq}) AS foo"
    )

    fq = (
        f"SELECT ROW_NUMBER() OVER(ORDER BY {cols[pkorder]}) + {str(last_id)} AS {outpk}, "
        f"{val_as_col}* FROM ("
            f"SELECT {', '.join([f'foo2.{c} AS {cols[c]}' for c in cols])}, "
            f"(ST_Dump({geom})).geom AS {geom} "
            f"FROM ({q}) AS foo2"
        ") AS foo3"
    )

    subfish = q_to_obj(db, fq, geomCol=geom, epsg=epsg)

    if outshp:
        df_to_shp(subfish, outshp)

        return outshp
    
    return subfish

