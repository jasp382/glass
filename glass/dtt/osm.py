"""
OSM to DB
"""

from __future__ import annotations

def osm_to_relationaldb(osmData: str, inSchema: dict, osmGeoTbl: dict[str, dict[str, str]],
                        osmCatTbl: dict, osmRelTbl: dict[str, dict[str, str]],
                        outSQL: str | None = None, db_name: str | None = None) -> tuple | str:
    """
    Load OSM data into PostgreSQL and convert it to a relational model: geometry
    tables, a key/value category table and feature-category relation tables.

    Parameters
    ----------
    osmData : str
        OSM file.
    inSchema : dict
        Input schema: ``'TBL'`` (ogr2ogr layers), ``'FID'``, ``'COLS'`` (columns
        of the geometry tables) and ``'NOT_KEYS'`` (columns that are not OSM
        keys).
    osmGeoTbl : dict
        Layer -> ``{'TBL': table, 'FID': id column}`` for the geometry tables.
    osmCatTbl : dict
        Category table: ``'TBL'``, ``'FID'``, ``'KEY_COL'``, ``'VAL_COL'`` and
        optional ``'COLS'``.
    osmRelTbl : dict
        Layer -> ``{'TBL': table, 'FID': id column}`` for the relation tables.
    outSQL : str, optional
        Dump the new tables to this SQL file.
    db_name : str, optional
        Database to create (named after the file by default).

    Returns
    -------
    tuple or str
        (geometry tables, category table, relation tables), or the SQL file.
    """
    
    from glass.pys      import obj_to_lst
    from glass.pys.oss  import fprop
    from glass.prop.sql import cols_name
    from glass.sql.q    import q_to_ntbl
    from glass.sql.db   import create_pgdb
    from glass.it.db    import osm_to_psql

    inSchema["TBL"] = obj_to_lst(inSchema["TBL"])
    
    # Create DB
    osm_fn = fprop(osmData, 'fn')
    osm_fn = osm_fn.replace('-', '').replace('.', '')
    db = create_pgdb(osm_fn if not db_name else db_name)
    
    # Send OSM data to Database
    osm_to_psql(osmData, db)
    
    # Get KEYS COLUMNS
    transcols = {}
    for tbl in inSchema["TBL"]:
        transcols[tbl] = [c for c in cols_name(
            db, tbl, sanitizeSpecialWords=None
        ) if c not in inSchema["NOT_KEYS"]]
    
    # Create osmGeoTbl
    osmgeotbl = [q_to_ntbl(db, osmGeoTbl[tbl]['TBL'], (
        f'SELECT {inSchema["FID"]} AS {osmGeoTbl[tbl]["FID"]}, '
        f'{", ".join(inSchema["COLS"])} '
        f'FROM {tbl}'
    ), api='psql') for tbl in inSchema["TBL"]]
    
    # Create OSM categories table
    qs = []
    for tbl in inSchema["TBL"]:
        qs.extend([(
            "SELECT '{keyV}' AS {keyC}, CAST({t}.{keyV} AS text) AS {valC} "
            "FROM {t} WHERE {t}.{keyV} IS NOT NULL "
            "GROUP BY {t}.{keyV}"
        ).format(
            keyV=c, t=tbl, keyC=osmCatTbl["KEY_COL"],
            valC=osmCatTbl["VAL_COL"]
        ) for c in transcols[tbl]])
    
    osmcatbl = q_to_ntbl(db, osmCatTbl["TBL"], (
        "SELECT row_number() OVER(ORDER BY {keyC}) "
        "AS {osmcatid}, {keyC}, {valC}{ocols} "
        "FROM ({q}) AS foo"
    ).format(
        q="SELECT {k}, {v} FROM ({t}) AS kvtbl GROUP BY {k}, {v}".format(
            k=osmCatTbl["KEY_COL"], v=osmCatTbl["VAL_COL"],
            t=" UNION ALL ".join(qs), 
        ) if len(inSchema["TBL"]) > 1 else " UNION ALL ".join(qs),
        keyC=osmCatTbl["KEY_COL"],
        osmcatid=osmCatTbl["FID"], valC=osmCatTbl["VAL_COL"],
        ocols="" if "COLS" not in osmCatTbl else ", {}".format(
            ", ".join(osmCatTbl["COLS"])
        )
    ), api='psql')
    
    # Create relation table
    osmreltbl = []
    for tbl in inSchema["TBL"]:
        qs = [(
            "SELECT {fid}, '{keyV}' AS key, CAST({t}.{keyV} AS text) AS osmval "
            "FROM {t} WHERE {t}.{keyV} IS NOT NULL"
        ).format(
            fid=inSchema["FID"], keyV=c, t=tbl
        ) for c in transcols[tbl]]
    
        osmreltbl.append(q_to_ntbl(db, osmRelTbl[tbl]["TBL"], (
            "SELECT foo.{fid} AS {nfid}, catbl.{osmcatfid} "
            "FROM ({mtbl}) AS foo INNER JOIN {catTbl} AS catbl "
            "ON foo.key = catbl.{catkey} AND foo.osmval = catbl.{catval}"
        ).format(
            mtbl=" UNION ALL ".join(qs), fid=inSchema["FID"],
            nfid=osmRelTbl[tbl]["FID"],
            catTbl=osmCatTbl["TBL"], osmcatfid=osmCatTbl["FID"],
            catkey=osmCatTbl["KEY_COL"], catval=osmCatTbl["VAL_COL"]
        ), api='psql'))
    
    if not outSQL:
        return osmgeotbl, osmcatbl, osmreltbl
    else:
        from glass.sql.bkup import dump_tbls
        
        return dump_tbls(db, osmgeotbl + [osmcatbl] + osmreltbl, outSQL)

