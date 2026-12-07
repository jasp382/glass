"""
Overlay operations using SQL
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd
    import geopandas as gpd


from glass.prop.sql import cols_name
from glass.pys      import obj_to_lst
from glass.sql.q    import q_to_ntbl, exec_write_q


def feat_within(db: str, left_tbl: str, left_geom: str, within_tbl: str, within_geom: str, out: str | None = None,
                left_cols: str | list[str] | None = None, within_cols: str | list[str] | None = None,
                outTblIsFile: bool | None = None, geom_col: str = 'left', join: str = 'INNER',
                outlyr: str | None = None, geomname: str = 'geometry') -> str:
    """
    Join the features of a table to the geometries of another table that contain
    them (``ST_Within``), e.g. points in polygons.

    Parameters
    ----------
    db : str
        SQLite or PostgreSQL database.
    left_tbl : str
        Table with the features.
    left_geom : str
        Its geometry column.
    within_tbl : str
        Table with the containing geometries.
    within_geom : str
        Its geometry column.
    out : str, optional
        Output table or file; if omitted, the SQL query is returned.
    left_cols : str or list of str, optional
        Columns of ``left_tbl`` to keep.
    within_cols : str or list of str, optional
        Columns of ``within_tbl`` to keep.
    outTblIsFile : bool, optional
        ``out`` is a file.
    geom_col : str, default 'left'
        Output geometry: ``'left'`` or ``'within'``.
    join : str, default 'INNER'
        ``'INNER'``, ``'LEFT'``, ``'RIGHT'`` or ``'OUTER'``.
    outlyr : str, optional
        Output layer (files).
    geomname : str, default 'geometry'
        Output geometry column.

    Returns
    -------
    str
        Output table/file, or the SQL query.
    """
    
    from glass.pys import obj_to_lst

    join = "INNER" if join != 'INNER' and join != 'LEFT' \
        and join != 'RIGHT' and join != 'OUTER' else join
    
    lcols = None if not left_cols else ", ".join([
        f"itbl.{c}" for c in obj_to_lst(left_cols)
    ])

    wcols = None if not within_cols else ", ".join([
        f"wtbl.{c}" for c in obj_to_lst(within_cols)
    ])

    geom_col = f"itbl.{left_geom}" if geom_col == 'left' else \
        f"wtbl.{within_geom}" if geom_col == 'within' \
            else f"itbl.{left_geom}"
    
    geoname = 'geometry' if not geomname else geomname
    
    if not lcols and not wcols:
        csel = "itbl.*, wtbl.*"
    
    elif lcols and not wcols:
        csel = lcols
        
    elif not lcols and wcols:
        csel = wcols
        
    else:
        csel = f"{lcols}, {wcols}"
    
    q = (
        f"SELECT {csel}, {geom_col} AS {geoname} "
        f"FROM {left_tbl} AS itbl "
        f"{join} JOIN {within_tbl} AS wtbl ON "
        f"ST_Within(itbl.{left_geom}, wtbl.{within_geom})"
    )

    if out and not outTblIsFile:
        q_to_ntbl(db, out, q, api="ogr2ogr")

        return out
    
    elif out and outTblIsFile:
        from glass.it.shp import dbtbl_to_shp

        dbtbl_to_shp(
            db, q, geoname, out, api="ogr2ogr",
            tableIsQuery=True, olyr=outlyr
        )

        return out
    
    else:
        return q


def feat_not_within(db: str, inTbl: str, inGeom: str, withinTbl: str, withinGeom: str, outTbl: str,
                    inTblCols: str | list[str] | None = None, outTblIsFile: bool | None = None,
                    apiToUse: str = 'OGR_SPATIALITE', geom_col: str | None = None) -> str:
    """
    Features of a table not within any geometry of another table.

    Parameters
    ----------
    db : str
        SQLite or PostgreSQL database.
    inTbl : str
        Input table.
    inGeom : str
        Its geometry column.
    withinTbl : str
        Table with the containing geometries.
    withinGeom : str
        Its geometry column.
    outTbl : str
        Output table or file.
    inTblCols : str or list of str, optional
        Columns to keep.
    outTblIsFile : bool, optional
        ``outTbl`` is a file.
    apiToUse : str, default 'OGR_SPATIALITE'
        ``'OGR_SPATIALITE'`` or ``'POSTGIS'``.
    geom_col : str, optional
        Geometry column to export (required for PostGIS to file).

    Returns
    -------
    str
        ``outTbl``.

    Raises
    ------
    ValueError
        If ``apiToUse`` is unknown or ``geom_col`` is missing.
    """
    
    

    selcols = "*" if not inTblCols else ", ".join(obj_to_lst(inTblCols))
    
    Q = (
        f"SELECT {selcols} FROM {inTbl} AS in_tbl WHERE ("
        f"in_tbl.{inGeom} NOT IN ("
            f"SELECT inin_tbl.{inGeom} FROM {withinTbl} AS wi_tbl "
            f"INNER JOIN {inTbl} AS inin_tbl ON "
            f"ST_Within(wi_tbl.{withinGeom}, inin_tbl.{inGeom})"
        "))"
    )
    
    if apiToUse == "OGR_SPATIALITE":
        if outTblIsFile:
            from glass.dtt.filter import sel_by_attr
            
            sel_by_attr(db, Q, outTbl, api_gis='ogr')
        
        else:
            from glass.sql.q import q_to_ntbl
            
            q_to_ntbl(db, outTbl, Q, api='ogr2ogr')
    
    elif apiToUse == "POSTGIS":
        if outTblIsFile:
            if not geom_col:
                raise ValueError((
                    "To export a PostGIS table to file, "
                    "geom_col must be specified"
                ))

            from glass.it.shp import dbtbl_to_shp
            
            dbtbl_to_shp(
                db, Q, geom_col, outTbl, api='pgsql2shp',
                tableIsQuery=True
            )
        
        else:
            q_to_ntbl(db, outTbl, Q, api='psql')
    
    else:
        raise ValueError((
            f"API {apiToUse} is not available. OGR_SPATIALITE and POSTGIS "
            "are the only valid options"
        ))
    
    return outTbl


def intersect_in_same_table(db_name: str, table: str, geomA: str, geomB: str, outtable: str,
                            intersectField: str = 'intersects', intersectGeom: bool | None = None,
                            colsSel: str | list[str] | None = None) -> str:
    """
    Test whether two geometry columns of the same PostGIS table intersect (0/1
    column), optionally storing the intersection.

    Parameters
    ----------
    db_name : str
        PostgreSQL database.
    table : str
        Table.
    geomA : str
        First geometry column.
    geomB : str
        Second geometry column.
    outtable : str
        Output table.
    intersectField : str, default 'intersects'
        Output flag column.
    intersectGeom : bool, optional
        Add an ``intersect_geom`` column.
    colsSel : str or list of str, optional
        Columns to keep.

    Returns
    -------
    str
        ``outtable``.
    """
    
    from glass.pys import obj_to_lst
    
    cols = obj_to_lst(colsSel)
    csel = "*" if not cols else ", ".join(cols)

    intgeom= "" if not intersectGeom else \
        f", ST_Intersection({geomA}, {geomB}) AS intersect_geom "
    
    intgeomcol = "" if not intersectGeom else ", intersect_geom "
    
    return q_to_ntbl(db_name, outtable, (
        f"SELECT {csel}, CASE "
            "WHEN interse IS TRUE "
            "THEN 1 ELSE 0 "
        f"END AS {intersectField} "
         f"{intgeomcol}FROM ("
            f"SELECT {csel}, ST_Intersects({geomA}, {geomB}) AS interse "
            f"{intgeom}FROM {table}"
         ") AS tst"
    ), api='psql')


def line_intersection_pnt(db: str, inTbl: str, outTbl: str) -> str:
    """
    Points where the lines of a PostGIS table cross each other, excluding the
    lines' own end points.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    inTbl : str
        Line table with ``gid`` and ``geom``.
    outTbl : str
        Output table.

    Returns
    -------
    str
        ``outTbl``.
    """
    
    # Get Points representing intersection
    Q_a = (
        "SELECT foo.gid, "
        "ST_Intersection(foo.geom, foo2.tstgeom) AS geom "
        "FROM (SELECT gid, geom FROM {t}) AS foo, ("
            "SELECT gid AS tstfid, geom AS tstgeom "
            f"FROM {inTbl}"
        ") AS foo2 "
        "WHERE foo.gid <> foo2.tstfid AND "
        "ST_Intersects(foo.geom, foo2.tstgeom)"
    )
    
    Q_b = (
        "SELECT gid AS ogid, (ST_Dump(geom)).geom AS geom FROM ("
            "SELECT gid, "
            "CASE "
                "WHEN ST_GeometryType(geom) = 'ST_LineString' "
                "THEN ST_Collect(ST_StartPoint(geom), ST_EndPoint(geom)) "
                "ELSE geom "
            "END AS geom FROM ("
                "SELECT gid, (ST_Dump(geom)).geom AS geom "
                f"FROM ({Q_a}) AS ttbl"
            ") AS tbl"
        ") AS tbll"
    )
    
    allpnt = q_to_ntbl(db, "all_pnt", Q_b)
    
    Q_main = (
        "SELECT ogid, (ogid - 1) AS ofid, geom FROM ("
            "SELECT mtbl.*, st_tbl.st_pnt, st_tbl.end_pnt, "
            "CASE "
                "WHEN mtbl.geom = st_tbl.st_pnt "
                "THEN 1 ELSE 0 "
            "END AS is_start, "
            "CASE "
                "WHEN mtbl.geom = st_tbl.end_pnt "
                "THEN 1 ELSE 0 "
            "END AS is_end "
            f"FROM {allpnt} AS mtbl INNER JOIN ("
                "SELECT gid, ST_StartPoint(geom) AS st_pnt, "
                "ST_EndPoint(geom) AS end_pnt FROM ("
                    "SELECT gid, (ST_Dump(geom)).geom AS geom "
                    f"FROM {inTbl}"
                ") AS foo"
            ") AS st_tbl "
            "ON mtbl.ogid = st_tbl.gid"
        ") AS foo WHERE is_start = 0 AND is_end = 0"
    )
    
    return q_to_ntbl(db, outTbl, Q_main)


def del_topoerror_shps(db: str, shps: str | list[str], epsg: int, outfolder: str) -> None:
    """
    Repair the geometries of vector files with PostGIS (``ST_MakeValid``) and
    export them.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    shps : str or list of str
        Vector files.
    epsg : int
        EPSG code.
    outfolder : str
        Output folder.
    """
    
    import os
    from glass.pys      import obj_to_lst
    from glass.prop.sql import cols_name
    from glass.it.db    import shp_to_psql
    from glass.it.shp   import dbtbl_to_shp
    
    shps = obj_to_lst(shps)
    
    TABLES = shp_to_psql(db, shps, srs=epsg, api="ogr2ogr")
    
    NTABLE = [q_to_ntbl(
        db, "nt_{}".format(t),
        "SELECT {cols}, ST_MakeValid({tbl}.geom) AS geom FROM {tbl}".format(
            cols = ", ".join([f"{TABLES[t]}.{x}" for x in cols_name(
                db, TABLES[t], sanitizeSpecialWords=None
            ) if x != 'geom']),
            tbl=TABLES[t]
        ), api='psql'
    ) for t in range(len(TABLES))]
    
    for t in range(len(NTABLE)):
        dbtbl_to_shp(db, NTABLE[t], "geom", os.path.join(
            outfolder, TABLES[t]), tableIsQuery=None, api='pgsql2shp')


# Dimension of each geometry type (ST_Dimension) and the type code used by
# ST_CollectionExtract (dimension + 1).
_GEOM_DIM = {'point': 0, 'line': 1, 'polygon': 2}

_GTYPE_DIM = {
    'POINT': 0, 'MULTIPOINT': 0,
    'LINESTRING': 1, 'MULTILINESTRING': 1,
    'POLYGON': 2, 'MULTIPOLYGON': 2,
}


def pg_geom_props(db: str, table: str, geom: str = 'geom') -> tuple[int, int]:
    """
    Dimension and SRID of a PostGIS geometry column.

    The type declared in ``geometry_columns`` is used when it is specific
    (e.g. ``MULTIPOLYGON``); for generic columns (``GEOMETRY``) the data is read.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    table : str
        Table name, optionally schema-qualified (``schema.table``).
    geom : str, default 'geom'
        Geometry column.

    Returns
    -------
    tuple of (int, int)
        ``(dimension, srid)``; dimension is 0 (points), 1 (lines) or 2 (polygons).

    Raises
    ------
    ValueError
        If the table has no geometries, or mixes dimensions or SRIDs.
    """

    import re

    from glass.sql.q import q_to_obj

    schema, name = table.split('.', 1) if '.' in table else (None, table)
    fschema = f"'{schema}'" if schema else "current_schema()"

    meta = q_to_obj(db, (
        "SELECT type, srid FROM geometry_columns "
        f"WHERE f_table_schema = {fschema} AND f_table_name = '{name}' "
        f"AND f_geometry_column = '{geom}'"
    ), db_api='psql')

    dim, srid = None, 0
    if meta.shape[0]:
        # PolygonZ, LineStringM... -> POLYGON, LINESTRING
        gtype = re.sub(r'(ZM|Z|M)$', '', str(meta.iloc[0]['type']).upper())
        dim   = _GTYPE_DIM.get(gtype)
        srid  = int(meta.iloc[0]['srid'] or 0)

    if dim is None or not srid:
        # Generic or unregistered column: read the data
        df = q_to_obj(db, (
            f"SELECT DISTINCT ST_Dimension({geom}) AS dim, ST_SRID({geom}) AS srid "
            f"FROM {table} WHERE {geom} IS NOT NULL AND NOT ST_IsEmpty({geom})"
        ), db_api='psql')

        if not df.shape[0]:
            raise ValueError(f"{table}.{geom} has no geometries")

        if df.dim.nunique() > 1:
            raise ValueError((
                f"{table}.{geom} mixes points, lines and/or polygons; keep only "
                "one type first (e.g. glass.prop.gql.select_main_geom_type)"
            ))

        if df.srid.nunique() > 1:
            raise ValueError(f"{table}.{geom} has more than one SRID")

        dim  = int(df.dim.iloc[0])
        srid = int(df.srid.iloc[0])

    return dim, srid


def st_pgintersection(db: str, tables: list[str], output: str | None = None,
                      geoms: str | list[str] = 'geom', pk: str | None = None,
                      cols: list[str | list[str] | None] | None = None,
                      geomtype: str | None = None, explode: bool = False,
                      new_pk: str = 'fid_pk', new_geom: str = 'geom',
                      outisfile: bool | None = None, olyr: str | None = None) -> str:
    """
    Intersection of two or more PostGIS tables.

    Keeps the areas (or lines, or points) common to a feature of every table,
    with the attributes of all of them. The geometry type of the result is
    detected automatically: it is the lowest dimension of the inputs (e.g.
    lines when lines are intersected with polygons).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    tables : list of str
        Tables to intersect (two or more), optionally schema-qualified. All
        must have the same SRID.
    output : str, optional
        Output table or file; if omitted, the SQL query is returned.
    geoms : str or list of str, default 'geom'
        Geometry column: one name for all tables, or one per table.
    pk : str, optional
        Id column of the first table. It is always kept in the output and
        defines the order of the output ids.
    cols : list, optional
        Columns to keep, one entry per table: a column, a list of columns,
        ``[]`` (none) or None (all). By default all columns of every table.
    geomtype : str, optional
        Force the output geometry: ``'point'``, ``'line'`` or ``'polygon'``.
        Detected from the inputs by default.
    explode : bool, default False
        Split multi-part results into single-part features (one row per part).
        By default the output is multi-part (MultiPolygon, etc.).
    new_pk : str, default 'fid_pk'
        Output id column.
    new_geom : str, default 'geom'
        Output geometry column.
    outisfile : bool, optional
        ``output`` is a file.
    olyr : str, optional
        Output layer (files with several layers, e.g. GeoPackage).

    Returns
    -------
    str
        Output table/file, or the SQL query.

    Raises
    ------
    ValueError
        Fewer than two tables, inconsistent ``geoms``/``cols``, unknown
        ``geomtype``, mixed geometry types or different SRIDs.

    Notes
    -----
    Column names repeated across tables get the table position as suffix
    (``name_2``, ``name_3``...); the columns of the first table keep their
    names, except if they clash with ``new_pk`` or ``new_geom``.

    Examples
    --------
    >>> st_pgintersection(
    ...     'mydb', ['parcels', 'flood_zones', 'parishes'],
    ...     output='/tmp/parcels_flood.gpkg', outisfile=True
    ... )
    """

    tables = obj_to_lst(tables)
    n = len(tables)

    if n < 2:
        raise ValueError("At least two tables are needed")

    geoms = obj_to_lst(geoms)
    geoms = geoms * n if len(geoms) == 1 else geoms
    if len(geoms) != n:
        raise ValueError("geoms must have one column or one per table")

    cols = [None] * n if cols is None else list(cols)
    if len(cols) != n:
        raise ValueError("cols must have one entry per table")

    # Geometry dimension and SRID of each table
    props = [pg_geom_props(db, t, g) for t, g in zip(tables, geoms)]

    srids = sorted({s for _, s in props})
    if len(srids) > 1:
        raise ValueError((
            f"The tables have different SRIDs ({srids}); "
            "reproject them to the same coordinate system first"
        ))

    if geomtype:
        if geomtype not in _GEOM_DIM:
            raise ValueError("geomtype must be 'point', 'line' or 'polygon'")
        dim = _GEOM_DIM[geomtype]
    else:
        dim = min(d for d, _ in props)

    # Output columns, renaming the repeated ones
    used   = {new_pk, new_geom}
    sel    = []
    pkname = None

    for i, (tbl, gcol, tcols) in enumerate(zip(tables, geoms, cols)):
        tcols = cols_name(db, tbl, api='psql') if tcols is None else \
            obj_to_lst(tcols)

        if i == 0 and pk:
            tcols = [pk] + [c for c in tcols if c != pk]

        for c in tcols:
            if c == gcol:
                continue

            alias, k = c, i + 1
            while alias in used:
                alias = f"{c}_{k}"
                k += 1

            used.add(alias)
            sel.append((f"t{i + 1}.{c}", alias))

            if i == 0 and c == pk:
                pkname = alias

    # Joins: each table must intersect all the previous ones
    # (bounding-box tests that use the spatial indexes)
    joins = f"FROM {tables[0]} AS t1"
    inter = f"t1.{geoms[0]}"

    for k in range(2, n + 1):
        conds = " AND ".join(
            f"ST_Intersects(t{j}.{geoms[j - 1]}, t{k}.{geoms[k - 1]})"
            for j in range(1, k)
        )
        joins += f" INNER JOIN {tables[k - 1]} AS t{k} ON {conds}"
        inter  = f"ST_Intersection({inter}, t{k}.{geoms[k - 1]})"

    # Only the parts with the output dimension (no stray points/lines
    # where polygons touch) and valid geometries
    gexp = f"ST_CollectionExtract(ST_MakeValid({inter}), {dim + 1})"
    gexp = f"(ST_Dump({gexp})).geom" if explode else f"ST_Multi({gexp})"

    inner_cols = ", ".join([f"{e} AS {a}" for e, a in sel] + [f"{gexp} AS {new_geom}"])
    outer_cols = ", ".join([a for _, a in sel] + [new_geom])
    order      = f"ORDER BY {pkname}" if pkname else ""

    q = (
        f"SELECT ROW_NUMBER() OVER({order}) AS {new_pk}, {outer_cols} "
        f"FROM (SELECT {inner_cols} {joins}) AS foo "
        f"WHERE NOT ST_IsEmpty({new_geom})"
    )

    if output and not outisfile:
        ntbl = q_to_ntbl(db, output, q, api='psql')

        # constraint/index names cannot have the schema
        cname = ntbl.split('.')[-1]

        exec_write_q(db, [(
            f"ALTER TABLE {ntbl} ADD CONSTRAINT "
            f"{cname}_pk PRIMARY KEY ({new_pk})"
        ), (
            f"CREATE INDEX {cname}_geom_idx ON "
            f"{ntbl} USING gist ({new_geom})"
        )], api='psql')

        return output

    elif output and outisfile:
        from glass.it.shp import dbtbl_to_shp

        dbtbl_to_shp(
            db, q, new_geom, output,
            api='ogr2ogr', tableIsQuery=True,
            olyr=olyr
        )

        return output

    else:
        return q



def check_autofc_overlap(checkShp: str, epsg: int, dbname: str, outOverlaps: str) -> str:
    """
    Write the features of a file that overlap, equal or contain other features
    of the same file (PostGIS).

    Parameters
    ----------
    checkShp : str
        Input file.
    epsg : int
        EPSG code.
    dbname : str
        PostgreSQL database (created).
    outOverlaps : str
        Output file.

    Returns
    -------
    str
        ``outOverlaps``.
    """
    
    import os
    from glass.sql.db import create_pgdb
    from glass.it.db  import shp_to_psql
    from glass.it.shp import dbtbl_to_shp
    
    create_pgdb(dbname)
    
    # Send data to postgresql
    table = shp_to_psql(dbname, checkShp, srs=epsg, api="pandas")
    
    # Produce result
    q = (
        "SELECT foo.* FROM ("
            f"SELECT * FROM {table}"
        ") AS foo, ("
            f"SELECT cat AS relcat, geom AS tst_geom FROM {table}"
        ") AS foo2 "
        "WHERE ("
            "ST_Overlaps(geom, tst_geom) IS TRUE OR "
            "ST_Equals(geom, tst_geom) IS TRUE OR "
            "ST_Contains(geom, tst_geom) IS TRUE"
        ") AND cat <> relcat"
    )
    
    resultTable = os.path.splitext(os.path.basename(outOverlaps))[0]
    q_to_ntbl(dbname, resultTable, q, api='psql')
    
    dbtbl_to_shp(
        dbname, resultTable, "geom",
        outOverlaps, api='psql', epsg=epsg
    )
    
    return outOverlaps


def st_erase(db: str, itbl: str, erase_tbl: str, igeom: str, erase_geom: str, otbl: str | None = None, method: int = 1) -> str:
    """
    Remove from the geometries of a table the areas covered by another table
    (``ST_Difference``).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    itbl : str
        Input table.
    erase_tbl : str
        Erase table.
    igeom : str
        Input geometry column.
    erase_geom : str
        Erase geometry column.
    otbl : str, optional
        Output table; if omitted, the SQL query is returned.
    method : int, default 1
        1 pairwise difference, 2 difference against the union of all erase
        geometries, 3 against the union of the intersecting ones.

    Returns
    -------
    str
        Output table, or the SQL query.
    """
    
    from glass.prop.sql import cols_name
    
    cols = ", ".join([f"tbla.{x}" for x in cols_name(
        db, itbl, api='psql'
    ) if x != igeom])

    method = 1 if method != 2 and method != 3 else method

    if method == 1:
        mq = (
            f"SELECT {cols}, "
            "CASE "
    	        f"WHEN tblb.{erase_geom} IS NOT NULL THEN "
    	        f"ST_Difference(tbla.{igeom}, tblb.{erase_geom}) "
    	        f"ELSE tbla.{igeom} "
            f"END AS {igeom} "
            f"FROM {itbl} AS tbla "
            f"LEFT JOIN {erase_tbl} AS tblb "
            f"ON ST_Intersects(tbla.{igeom}, tblb.{erase_geom})"
        )

        q = (
            f"SELECT {cols}, "
            f"(ST_Dump(ST_UnaryUnion(ST_Collect({igeom})))).geom AS {igeom} "
            f"FROM ({mq}) AS tbla "
            f"GROUP BY {cols}"
        )
    
    elif method == 2:
        q = (
            f"SELECT {cols}, "
            f"ST_Difference(tbla.{igeom}, tblb.{erase_geom}) AS {igeom} "
            f"FROM {itbl} AS tbla, ("
                f"SELECT ST_UnaryUnion(ST_Collect({erase_geom})) AS {erase_geom} "
                f"FROM {erase_tbl}"
            ") AS tblb "
        )
    
    elif method == 3:
        q = (
            f"SELECT {cols}, "
            f"ST_Difference(tbla.{igeom}, tblb.{erase_geom}) AS {igeom} "
            f"FROM {itbl} AS tbla, ("
                f"SELECT ST_UnaryUnion(ST_Collect(mtbl.{erase_geom})) AS {erase_geom} "
                f"FROM {erase_tbl} AS mtbl "
                f"INNER JOIN {itbl} AS jtbl "
                f"ON ST_Intersects(mtbl.{erase_geom}, jtbl.{igeom})"
            ") AS tblb"
        )
    
    if otbl:
        return q_to_ntbl(db, otbl, q, api='psql')
    
    return q


def st_erase_opt(db: str, itbl: str, ipk: str, erase_tbl: str, igeom: str, erase_geom: str, otbl: str | None = None) -> str:
    """
    Erase optimised for large tables: each feature is differenced only against
    the intersecting erase geometries (best with subdivided erase geometries).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    itbl : str
        Input table.
    ipk : str
        Id column.
    erase_tbl : str
        Erase table.
    igeom : str
        Input geometry column.
    erase_geom : str
        Erase geometry column.
    otbl : str, optional
        Output table; if omitted, the SQL query is returned.

    Returns
    -------
    str
        Output table, or the SQL query.
    """

    cols = ", ".join([f"tbla.{x}" for x in cols_name(
        db, itbl, api='psql'
    ) if x != igeom and x != ipk])

    valopk, opk, nk = None, '', 0
    while not valopk:
        opk = f"prev_{ipk}" if not nk else f"prev_{ipk}_{str(nk)}"

        if opk not in cols:
            valopk = True

        nk += 1

    q = (
        f"SELECT ROW_NUMBER() OVER(ORDER BY {ipk}) AS {ipk}, "
        f"tbla.{ipk} AS {opk}, {cols}, "
        f"(ST_Dump(ST_UnaryUnion(ST_Collect({igeom})))).geom AS {igeom} "
        "FROM ("
            f"SELECT tbla.{ipk}, {cols}, "
            "CASE "
	            f"WHEN tblb.{ipk} IS NOT NULL THEN "
	            f"ST_Difference(tbla.{igeom}, tblb.{erase_geom}) "
	            f"ELSE tbla.{igeom} " 
            f"END AS {igeom} "
            f"FROM {itbl} AS tbla "
            "LEFT JOIN ("
	            f"SELECT DISTINCT j.{ipk}, r.{erase_geom} "
	            f"FROM {erase_tbl} AS r "
	            f"INNER JOIN {itbl} AS j "
	            f"ON ST_Intersects(r.{erase_geom}, j.{igeom})"
            ") AS tblb "
            f"ON tbla.{ipk} = tblb.{ipk}"
        ") AS tbla "
        f"GROUP BY tbla.{ipk}, {cols}"
    )

    if otbl:
        return q_to_ntbl(db, otbl, q, api='psql')

    return q


def st_pgerase(db: str, itbl: str, ipk: str, erase_tbl: str, igeom: str, egeom: str, otbl: str | None = None,
               selcols: str | list[str] | None = None) -> str:
    """
    Erase in PostGIS keeping the features that do not intersect any erase
    geometry.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    itbl : str
        Input table.
    ipk : str
        Id column.
    erase_tbl : str
        Erase table.
    igeom : str
        Input geometry column.
    egeom : str
        Erase geometry column.
    otbl : str, optional
        Output table; if omitted, the SQL query is returned.
    selcols : str or list of str, optional
        Columns to keep.

    Returns
    -------
    str
        Output table, or the SQL query.
    """

    # Get columns to be selected
    clst = obj_to_lst(selcols) if selcols else \
        cols_name(db, itbl, api='psql')
    
    cols = ", ".join([f"tbla.{x}" for x in clst if x != igeom and x != ipk])

    valopk, opk, nk = None, '', 0
    while not valopk:
        opk = f"ori_{ipk}" if not nk else f"ori_{ipk}_{str(nk)}"

        if opk not in cols:
            valopk = True
        
        nk += 1

    q = (
        f"SELECT ROW_NUMBER() OVER(ORDER BY tbla.{ipk}) AS {ipk}, "
        f"tbla.{ipk} AS {opk}, {cols}, {igeom} "
        "FROM ("
            f"SELECT tbla.{ipk}, {cols}, "
            f"(ST_Dump(tbla.{igeom})).geom AS {igeom} "
            "FROM ("
                f"SELECT tbla.{ipk}, {cols}, "
                "CASE "
                    f"WHEN tblb.{ipk} IS NOT NULL THEN "
                    f"ST_Difference(tbla.{igeom}, tblb.{egeom}) "
                    f"ELSE tbla.{igeom} "
                f"END AS {igeom} "
                f"FROM {itbl} AS tbla "
                "LEFT JOIN ("
                    f"SELECT j.{ipk}, "
                    f"ST_UnaryUnion(ST_Collect(r.{egeom})) AS {egeom} "
                    f"FROM {erase_tbl} AS r "
                    f"INNER JOIN {itbl} AS j "
                    f"ON ST_Intersects(r.{egeom}, j.{igeom}) "
                    f"GROUP BY j.{ipk}"
                ") AS tblb "
                f"ON tbla.{ipk} = tblb.{ipk}"
            ") AS tbla"
        ") AS tbla"
    )

    if otbl:
        ntbl = q_to_ntbl(db, otbl, q, api='psql')

        exec_write_q(db, [(
            f"ALTER TABLE {ntbl} ADD CONSTRAINT "
            f"{ntbl}_pk PRIMARY KEY ({ipk})"
        ), (
            f"CREATE INDEX {ntbl}_geom_idx ON "
            f"{ntbl} USING gist ({igeom})"
        )], api='psql')

        return otbl
    
    return q


def st_touching(db: str, atbl: str, ageom: str, btbl: str, bgeom: str, otbl: str | None = None,
                acols: str | list[str] | None = None, bcols: str | list[str] | None = None,
                awhr: str | None = None, bwhr: str | None = None) -> str:
    """
    Shared boundaries (lines) between touching polygons of two tables.

    Parameters
    ----------
    db : str
        PostgreSQL database.
    atbl : str
        Table A.
    ageom : str
        Geometry column of A (also the output geometry name).
    btbl : str
        Table B.
    bgeom : str
        Geometry column of B.
    otbl : str, optional
        Output table; if omitted, the SQL query is returned.
    acols : str or list of str, optional
        Columns of A.
    bcols : str or list of str, optional
        Columns of B.
    awhr : str, optional
        Condition on A.
    bwhr : str, optional
        Condition on B.

    Returns
    -------
    str
        Output table, or the SQL query.
    """

    _acols = obj_to_lst(acols) if acols else cols_name(db, atbl, api='psql')
    _bcols = obj_to_lst(bcols) if bcols else cols_name(db, btbl, api='psql')
    
    acstr = ", ".join([f"t.{x}" for x in _acols if x != ageom])
    bcstr = ", ".join([f"j.{y}" for y in _bcols if y != bgeom])

    _atbl = f"{atbl} AS t" if not awhr else (
        f"(SELECT * FROM {atbl} WHERE {awhr}) AS t"
    )

    _btbl = f"{btbl} AS j" if not bwhr else (
        f"(SELECT * FROM {btbl} WHERE {bwhr}) AS j"
    )

    q = (
        f"SELECT {acstr}, {bcstr}, "
        f"ST_Intersection(t.{ageom}, j.{bgeom}) AS {ageom} "
        f"FROM {_atbl} "
        f"LEFT JOIN {_btbl} "
        f"ON ST_Touches(t.{ageom}, j.{bgeom}) "
        f"WHERE ST_Intersection(t.{ageom}, j.{bgeom}) IS NOT NULL"
    )

    if otbl:
        ntbl = q_to_ntbl(db, otbl, q, api='psql')

        return ntbl

    return q



def points_in_polygons(db: str, pnt: str, pnt_geom: str, poly: str, poly_attr: str | list[str], poly_geom: str,
                       outtbl: str | None = None, pnt_whr: str | None = None,
                       pntattr: str | list[str] | None = None) -> str | pd.DataFrame | gpd.GeoDataFrame:
    """
    Attributes of the polygons containing each point (PostGIS).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    pnt : str
        Point table.
    pnt_geom : str
        Point geometry column.
    poly : str
        Polygon table.
    poly_attr : str or list of str
        Polygon columns to add.
    poly_geom : str
        Polygon geometry column.
    outtbl : str, optional
        Output table; a DataFrame is returned if omitted.
    pnt_whr : str, optional
        Condition on the points.
    pntattr : str or list of str, optional
        Point columns (all by default).

    Returns
    -------
    str, pandas.DataFrame or geopandas.GeoDataFrame
        ``outtbl``, or the result.
    """

    from glass.pys   import obj_to_lst
    from glass.sql.q import q_to_obj, q_to_ntbl

    icols = obj_to_lst(pntattr) if pntattr else []
    pntcols = "pnt.*" if not pntattr else ", ".join([
        f"pnt.{c}" for c in icols
    ])

    polycols = ", ".join([f"poly.{c}" for c in obj_to_lst(poly_attr)])

    whr = f" AND {pnt_whr}"

    q = (
        f"SELECT {pntcols}, {polycols} "
        f"FROM {pnt} AS pnt, {poly} AS poly "
        f"WHERE ST_Contains({poly_geom}, {pnt_geom}) IS TRUE{whr}"
    )

    if outtbl:
        _out = q_to_ntbl(db, outtbl, q)
    
    else:
        if pnt_geom in icols or not pntattr:
            _out = q_to_obj(db, q, geomCol=pnt_geom)
        else:
            _out = q_to_obj(db, q, geomCol=None)
    
    return _out



def st_pgleft_union(db: str, left_tbl: str, right_tbl: str, lpk: str, lgeom: str, rgeom: str, out: str | None = None,
                    left_cols: str | list[str] | None = None) -> str:
    """
    Intersect the left table with the right table and keep the non-intersected
    parts of the left geometries (intersection + erase).

    Parameters
    ----------
    db : str
        PostgreSQL database.
    left_tbl : str
        Left table.
    right_tbl : str
        Right table.
    lpk : str
        Id column of the left table.
    lgeom : str
        Left geometry column.
    rgeom : str
        Right geometry column.
    out : str, optional
        Output table; if omitted, the SQL query is returned.
    left_cols : str or list of str, optional
        Left columns (all by default).

    Returns
    -------
    str
        Output table, or the SQL query.
    """

    left_cols = obj_to_lst(left_cols) if left_cols else \
        cols_name(db, left_tbl, api='psql')
    
    lcols = [x for x in left_cols if x != lgeom and x != lpk]

    strcols = ", ".join(lcols)
    

    # Query intersection
    qint = st_pgintersection(
        db, [left_tbl, right_tbl], geoms=[lgeom, rgeom], pk=lpk,
        cols=[lcols, []], geomtype='polygon', new_geom=lgeom
    )

    # Query erase
    qerase = st_pgerase(
        db, left_tbl, lpk, right_tbl,
        lgeom, rgeom, selcols=lcols
    )

    # Final query
    q = (
        f"SELECT ROW_NUMBER() OVER(ORDER BY {lpk}) AS {lpk}, "
        f"{lpk} AS {lpk}_0, {strcols}, {lgeom} FROM ("
            f"SELECT {lpk}, {strcols}, {lgeom} "
            f"FROM ({qerase}) AS foo "
            "UNION ALL "
            f"SELECT {lpk}, {strcols}, {lgeom} "
            f"FROM ({qint}) AS tst"
        ") AS fq"
    )

    if out:
        ntbl = q_to_ntbl(db, out, q, api='psql')

        exec_write_q(db, [(
            f"ALTER TABLE {ntbl} ADD CONSTRAINT "
            f"{ntbl}_pk PRIMARY KEY ({lpk})"
        ), (
            f"CREATE INDEX {ntbl}_geom_idx ON "
            f"{ntbl} USING gist ({lgeom})"
        )], api='psql')

        return ntbl
    
    return q

