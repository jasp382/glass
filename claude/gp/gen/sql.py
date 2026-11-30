"""
Generalization tools using SpatiaLite or PostGIS
"""

from __future__ import annotations

from glass.prop.sql import cols_name
from glass.pys import obj_to_lst


def st_dissolve(db: str, table: str, geomcol: str, outTable: str, whrClause: str | None = None,
                diss_cols: str | list[str] | None = None, outTblIsFile: bool | None = None,
                valascol: dict[str, str] | None = None, olyr: str | None = None,
                geomout: str | None = None, api: str = 'sqlite', multipart: bool = True) -> str:
    """
    Dissolve geometries in SpatiaLite or PostGIS
    (``ST_UnaryUnion(ST_Collect())``).

    Parameters
    ----------
    db : str
        SQLite file or PostgreSQL database.
    table : str
        Input table.
    geomcol : str
        Geometry column.
    outTable : str
        Output table or file.
    whrClause : str, optional
        SQL condition.
    diss_cols : str or list of str, optional
        Columns to dissolve by (everything is merged if omitted).
    outTblIsFile : bool, optional
        Write to a file instead of a table.
    valascol : dict of {str: str}, optional
        Extra output columns: name -> constant/expression.
    olyr : str, optional
        Output layer name (files).
    geomout : str, optional
        Output geometry column (``geomcol`` by default).
    api : str, default 'sqlite'
        ``'sqlite'`` or ``'psql'``.
    multipart : bool, default True
        Keep multipart geometries (False splits them with ``ST_Dump``).

    Returns
    -------
    str
        ``outTable``.
    """
    
    diss_cols = obj_to_lst(diss_cols) if diss_cols else None
    sel_cols = "" if not diss_cols else f' {", ".join(diss_cols)},'

    if valascol:
        excols = ", ".join({f"{valascol[k]} AS {k}" for k in valascol})
        excols = f", {excols}," if sel_cols else f" {excols},"
    else:
        excols = ""

    gout = geomcol if not geomout else geomout
    whr = "" if not whrClause else f" WHERE {whrClause}"

    gby = "" if not diss_cols else f" GROUP BY {', '.join(diss_cols)}"

    dumps = "(ST_Dump(" if not multipart else ""
    dumpe = ")).geom" if not multipart else ""
    
    sql = (
        f"SELECT ROW_NUMBER() OVER(ORDER BY (SELECT NULL)) AS tfid,{sel_cols}{excols} "
        f"{dumps}ST_UnaryUnion(ST_Collect({geomcol})){dumpe} AS {gout} "
        f"FROM {table}{whr}{gby}"
    )
    
    if outTblIsFile:
        if api == 'sqlite':
            from glass.dtt.filter import sel_by_attr
            
            sel_by_attr(db, sql, outTable, api_gis='ogr')
        
        elif api == 'psql':
            from glass.it.shp import dbtbl_to_shp
            
            dbtbl_to_shp(
                db, sql, gout, outTable,
                api='ogr2ogr', tableIsQuery=True,
                olyr=olyr
            )
    
    else:
        from glass.sql.q import q_to_ntbl
        
        q_to_ntbl(
            db, outTable, sql,
            api='ogr2ogr' if api == 'sqlite' else 'psql'
        )
    
    return outTable



def st_diss_adjacentpoly(db: str, tbl: str, pk: str, geom: str, otbl: str | None = None, areathreshold: float = 1000,
                         dissrule: str = 'length', cols: str | list[str] | None = None, multipart: bool = True) -> str:
    """
    Merge polygons smaller than a threshold into the adjacent polygon with the
    longest shared boundary (or the largest area), in PostGIS.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    tbl : str
        Polygon table.
    pk : str
        Id column.
    geom : str
        Geometry column.
    otbl : str, optional
        Output table.
    areathreshold : float, default 1000
        Area threshold.
    dissrule : str, default 'length'
        ``'length'`` (longest shared boundary) or ``'area'`` (largest
        neighbour).
    cols : str or list of str, optional
        Columns to keep.
    multipart : bool, default True
        Keep multipart geometries.

    Returns
    -------
    str
        Output table.

    Notes
    -----
    Small polygons that touch no large polygon are removed.
    """

    from glass.sql.q import q_to_ntbl, exec_write_q
    from glass.prop.sql import cols_type2, check_last_id

    _cols = obj_to_lst(cols) if cols else cols_name(db, tbl, api='psql')

    jcols = ", ".join([c for c in _cols if c != pk and c != geom])

    tcols = ", ".join([f"j.{c}" for c in _cols if c != pk and c != geom])

    foo = ", ".join([f"foo.{c}" for c in _cols if c != pk and c != geom])

    foo2 = ", ".join([f"foo2.{c}" for c in _cols if c != pk and c != geom])
    foo3 = ", ".join([f"foo3.{c}" for c in _cols if c != pk and c != geom])

    tblcolstype = cols_type2(db, tbl)

    smallcols = [f"NULL::{tblcolstype[c]} AS {c}" for c in _cols if c!= pk and c != geom]

    lastid = check_last_id(db, pk, tbl)

    whr_rule = "foo.lenval = foo.lenmax" if dissrule == 'length' else \
        "foo.toucharea = foo.tareamax"

    # Aggregate small polygons
    small = (
        f"SELECT ROW_NUMBER() OVER(ORDER BY {geom}) AS {pk}, "
        f'{", ".join(smallcols)}, '
        f"ST_UnaryUnion(small.{geom}) AS geom "
        "FROM ("
            f"SELECT unnest(ST_ClusterIntersecting({geom})) AS {geom} "
            "FROM ("
                f"SELECT {geom} FROM {tbl} "
                f"WHERE ST_Area({geom}) < {str(areathreshold)}"
            ") AS tsm"
        ") AS small "
        f"GROUP BY small.{geom}"
    )

    mpoly = (
        f"SELECT {pk}, {jcols}, {geom} "
        f"FROM {tbl} "
        f"WHERE ST_Area({geom}) > {str(areathreshold)}"
    )

    touchq = (
        f"SELECT t.{pk} AS oldpk, j.{pk}, {tcols}, "
        f"ST_Length(ST_Intersection(t.{geom}, j.{geom})) AS lenval, "
        f"MAX(ST_Length(ST_Intersection(t.{geom}, j.{geom}))) "
            f"OVER(PARTITION BY t.{pk} ORDER BY t.{pk}) AS lenmax, "
        f"ST_Area(j.{geom}) AS toucharea, "
        f"MAX(ST_Area(j.{geom})) "
            f"OVER(PARTITION BY t.{pk} ORDER BY t.{pk}) AS tareamax, "
        f"t.{geom} "
        f"FROM ("
            f"SELECT sml.{pk}, sml.{geom} FROM ({small}) AS sml "
            f"WHERE ST_Area(sml.{geom}) < {str(areathreshold)}"
        ") AS t "
        f"LEFT JOIN ({mpoly}) AS j "
        f"ON ST_Touches(t.{geom}, j.{geom}) "
        f"WHERE ST_Length(ST_Intersection(t.{geom}, j.{geom})) IS NOT NULL"
    )

    mq = (
        f"SELECT {pk}, {foo2}, "
        f"ST_UnaryUnion(ST_Collect(foo2.{geom})) AS {geom} "
        f"FROM ("
            f"{mpoly} "
            "UNION ALL "
            f"SELECT foo.{pk}, {foo}, foo.{geom} "
            f"FROM ({touchq}) AS foo "
            f"WHERE {whr_rule} "
            "UNION ALL "
            f"SELECT {str(lastid)} + foo3.{pk} AS {pk}, {foo3}, foo3.{geom} "
            f"FROM ({small}) AS foo3 "
            f"WHERE ST_Area(foo3.{geom}) > {str(areathreshold)}"
        ") AS foo2 "
        f"GROUP BY {pk}, {foo2}"
    )

    if not multipart:
        _mq = (
            f"SELECT ROW_NUMBER() OVER(ORDER BY {pk}) AS {pk}, "
            f"(ST_Dump({geom})).geom AS {geom} "
            f"FROM ({mq}) AS foo3"
        )
    
    else:
        _mq = mq

    if otbl:
        ntbl = q_to_ntbl(db, otbl, _mq, api='psql')

        exec_write_q(db, [(
            f"ALTER TABLE {ntbl} ADD CONSTRAINT "
            f"{ntbl}_pk PRIMARY KEY ({pk})"
        ), (
            f"CREATE INDEX {ntbl}_geom_idx ON "
            f"{ntbl} USING gist ({geom})"
        )], api='psql')

        return otbl

    return mq

