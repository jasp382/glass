"""
Pre-analysis of the potential for afforestation / reforestation.

Identifies, inside one or more areas of interest, the land where a plantation
is possible and classifies it by slope. Developed for carbon-market projects
(Sylvestris Atlantica, 2023-2024). The full method is described in
``docs/workflows/afforestation_preanalysis.md``.

Requires PostgreSQL/PostGIS and GRASS GIS.
"""

from __future__ import annotations

import os
import re

from glass.pys.oss import fprop, mkdir


def _feat_count(shp: str, where: str | None = None) -> int:
    """Number of features of a vector file, optionally filtered."""

    from osgeo import ogr

    ds = ogr.Open(shp)
    if ds is None:
        raise ValueError(f"Cannot open {shp}")

    lyr = ds.GetLayer()
    if where:
        lyr.SetAttributeFilter(where)

    n = lyr.GetFeatureCount()
    ds = None

    return n


def _is_projected(epsg: int) -> bool:
    """True if the EPSG code is a projected coordinate system."""

    from osgeo import osr

    srs = osr.SpatialReference()
    srs.ImportFromEPSG(int(epsg))

    return bool(srs.IsProjected())


def afor_preanalysis(aoi: str, lulc: str, dem: str, output: str,
                     lulc_col: str | None = None, fgc: str | None = None,
                     fgc_col: str | None = None, osm: str | None = None,
                     excl: str | list[str] | dict[str, str | None] | None = None,
                     rules: str | dict = 'cos', workspace: str | None = None,
                     dbname: str | None = None, nodata: int = 4) -> str:
    """
    Areas with potential for afforestation / reforestation, classified by slope.

    Removes from the areas of interest the land where a plantation is not
    possible and classifies what remains:

    1. Roads extracted from OpenStreetMap (with a buffer);
    2. Land-use classes ``LULC_EXCLUDE`` (artificial, agricultural, water,
       beaches, bare rock...);
    3. Fuel-break strips (FGC) of categories not in ``FGC``;
    4. Exclusion layers (``excl``), e.g. active investment projects (IFAP),
       ICNF primary fuel-break network;
    5. Areas smaller than ``MIN_AREA`` (1 ha);
    6. Fuel-break strips of category ``FGC_ELEV`` outside the elevation range
       ``FGC_ELEV_RANGE``;
    7. Areas (contiguous regions) smaller than ``MIN_AREA`` or with more than
       ``MAX_FOREST_PERC`` % of forest (``LULC_FOREST``).

    Steps 1-5 are done in PostGIS (vector); steps 6-7 in GRASS GIS (raster,
    with the resolution of the DEM).

    Parameters
    ----------
    aoi : str
        Areas of interest (polygons): municipality, properties, common land
        (baldios)...
    lulc : str
        Land-use map, vector (e.g. COS 2023, needs ``lulc_col``) or raster
        (e.g. COSc). Already clipped to the study area.
    dem : str
        Digital terrain model (DTM), preferably 2 m (DGT LiDAR). Defines the
        resolution and extent of the raster analysis.
    output : str
        Output raster (GeoTIFF). Values: 0 forest share above the limit,
        1 slope < 35 %, 2 slope 35-60 %, 3 slope > 60 % (``nodata`` = not
        eligible).
    lulc_col : str, optional
        Column with the land-use code (vector ``lulc`` only).
    fgc : str, optional
        Fuel-break strips of the municipal plan (PMDFCI).
    fgc_col : str, optional
        Column of ``fgc`` with the strip category (e.g. ``DESC_FGC``).
        Required if ``fgc`` is given.
    osm : str, optional
        OpenStreetMap extract (``.pbf``/``.osm``) of the study area, used to
        get the roads.
    excl : str, list of str or dict, optional
        Polygon layers removed entirely (e.g. active IFAP projects, ICNF
        primary network). A dict ``{file: where}`` filters each file with an
        OGR SQL clause (``None`` = all features).
    rules : str or dict, default 'cos'
        Classification rules: ``'cos'`` (COS 2018/2023 level 4 codes),
        ``'cosc'`` (COSc codes), a JSON file or a dict.
        See :mod:`glass.ete.afor.rules`.
    workspace : str, optional
        Folder for intermediate data (GeoPackage, GRASS location). By
        default a new folder next to ``output``.
    dbname : str, optional
        PostgreSQL database for the vector steps. Default
        ``afor_<output name>``. **Dropped and recreated if it exists.**
    nodata : int, default 4
        NoData value of the output raster.

    Returns
    -------
    str
        ``output``.

    Raises
    ------
    ValueError
        Missing column names, data in a geographic or different coordinate
        system, or nothing left after the vector steps.

    Notes
    -----
    All inputs must use the same projected coordinate system, in metres
    (e.g. EPSG:3763 - PT-TM06/ETRS89).

    The OGR SQL filters on ``fgc_col`` compare with text values
    (``DESC_FGC <> '8'``), as in the FGC layers of the PMDFCI.

    Examples
    --------
    >>> afor_preanalysis(
    ...     '/data/roi.shp', '/data/cosc.tif', '/data/mdt_2m.tif',
    ...     '/data/out/preanls.tif', fgc='/data/fgc.shp', fgc_col='DESC_FGC',
    ...     osm='/data/area.pbf', excl=['/data/ifap_projects.shp'],
    ...     rules='cosc'
    ... )
    """

    from glass.ete.afor.rules import get_rules
    from glass.prop.df import is_rst
    from glass.prop.prj import get_epsg
    from glass.prop.rst import get_cellsize
    from glass.sql.db import create_pgdb
    from glass.it.db import shp_to_psql
    from glass.sql.q import exec_write_q, q_to_ntbl
    from glass.gp.ovl.sql import st_pgerase
    from glass.gp.gen.sql import st_dissolve
    from glass.gp.seg.sql import geomseg_to_newtbl
    from glass.it.shp import db_to_gpkg
    from glass.prop.sql import row_num
    from glass.wenv.grs import grass_session

    # ------------------------------------------------------------------
    # Check inputs
    # ------------------------------------------------------------------

    rul = get_rules(rules)

    lulc_isrst = bool(is_rst(lulc))
    if not lulc_isrst and not lulc_col:
        raise ValueError("lulc is a vector: lulc_col is required")

    if fgc and not fgc_col:
        raise ValueError("fgc is given: fgc_col is required")

    excl = {} if not excl else excl if isinstance(excl, dict) else \
        {f: None for f in ([excl] if isinstance(excl, str) else excl)}

    epsg = get_epsg(aoi)
    if not epsg or not _is_projected(epsg):
        raise ValueError((
            f"{aoi} must be in a projected coordinate system "
            "in metres (e.g. EPSG:3763)"
        ))

    for f in [dem, lulc, fgc, *excl.keys()]:
        if not f:
            continue
        fepsg = get_epsg(f)
        if fepsg and fepsg != epsg:
            raise ValueError(
                f"{f} is in EPSG:{fepsg}; all inputs must be in EPSG:{epsg}"
            )

    # Pixels in the minimum area
    csize = get_cellsize(dem)
    minpx = max(1, int(round(rul["MIN_AREA"] / (csize[0] * abs(csize[1])), 0)))

    # Workspace and database
    ws = workspace if workspace else mkdir(
        os.path.dirname(os.path.abspath(output)), timerand=True
    )
    gpkg = os.path.join(ws, f"{fprop(output, 'fn')}.gpkg")

    db = dbname if dbname else re.sub(
        r'[^a-z0-9_]', '_', f"afor_{fprop(output, 'fn', forceLower=True)}"
    )
    db = create_pgdb(db, overwrite=True)

    # ------------------------------------------------------------------
    # Vector steps (PostGIS)
    # ------------------------------------------------------------------

    erase_tbls = []

    # 1) Roads from OpenStreetMap (OSM2LULC module 2: roads with buffer)
    if osm:
        from glass.cons.otol import nomenclature_id, module_osmtags
        from glass.cons.otol import OTOL_GEOM, OTOL_LULC
        from glass.it.db import osm_to_psql
        from glass.ete.otol.vec import module_2

        osm_to_psql(osm, db)

        mod_tags = module_osmtags(nomenclature_id('uatlas'))
        roads, _ = module_2(mod_tags, db, epsg, None, "roads_table")

        if roads:
            exec_write_q(db, [(
                f"ALTER TABLE {roads} ADD CONSTRAINT "
                f"{roads}_pk PRIMARY KEY ({OTOL_LULC})"
            ), (
                f"CREATE INDEX {roads}_geom_idx ON "
                f"{roads} USING gist ({OTOL_GEOM})"
            )], api='psql')

            # Split big polygons: faster ST_Difference
            erase_tbls.append(geomseg_to_newtbl(
                db, roads, OTOL_LULC, OTOL_GEOM, 'polygon', epsg,
                f'{roads}_seg', subdivide_factor=10
            ))

    # Import vector data (ogr2ogr: geometry "geom", id "ogc_fid")
    tnames = {aoi: 'aoi'}
    whr = {aoi: None}

    if fgc:
        tnames[fgc] = 'fgc'
        # Strips that prevent a plantation: all categories not in FGC
        whr[fgc] = " AND ".join(
            [f"{fgc_col}<>'{c}'" for c in rul["FGC"]]
        ) or None

    for i, f in enumerate(excl):
        tnames[f] = f'excl_{i + 1}'
        whr[f] = excl[f]

    if not lulc_isrst:
        tnames[lulc] = 'lulc'
        whr[lulc] = " OR ".join(
            [f"{lulc_col}={c}" for c in rul["LULC_EXCLUDE"]]
        )

    srcs = list(tnames.keys())
    tbls = shp_to_psql(db, srcs, api='ogr2ogr', tnames=tnames, whr=whr)
    tbls = dict(zip(srcs, [tbls] if isinstance(tbls, str) else tbls))

    # 3) Fuel-break strips: dissolve and split
    if fgc and row_num(db, tbls[fgc], api='psql'):
        fgc_diss = st_dissolve(db, tbls[fgc], 'geom', 'fgc_diss', api='psql')

        exec_write_q(db, [(
            f"ALTER TABLE {fgc_diss} ADD CONSTRAINT "
            f"{fgc_diss}_pk PRIMARY KEY (tfid)"
        ), (
            f"CREATE INDEX {fgc_diss}_geom_idx ON "
            f"{fgc_diss} USING gist (geom)"
        )], api='psql')

        erase_tbls.append(geomseg_to_newtbl(
            db, fgc_diss, 'tfid', 'geom', 'polygon', epsg,
            'fgc_seg', subdivide_factor=10
        ))

    # 4) Exclusion layers and 2) land-use classes (vector map)
    erase_tbls.extend([tbls[f] for f in excl])

    if not lulc_isrst:
        erase_tbls.append(tbls[lulc])

    # Erase everything from the areas of interest
    pareas = tbls[aoi]
    for i, tbl in enumerate(erase_tbls):
        if not row_num(db, tbl, api='psql'):
            continue

        pareas = st_pgerase(
            db, pareas, 'ogc_fid', tbl, 'geom', 'geom',
            otbl=f'aoi_v{i + 1}'
        )

    # 5) Areas with at least MIN_AREA
    eligible = q_to_ntbl(db, 'eligible', (
        f"SELECT * FROM {pareas} "
        f"WHERE ST_Area(geom) >= {rul['MIN_AREA']}"
    ), api='psql')

    if not row_num(db, eligible, api='psql'):
        raise ValueError(
            "No area left after removing roads, land use, FGC and exclusions"
        )

    db_to_gpkg(db, gpkg, tbls=eligible)

    # ------------------------------------------------------------------
    # Raster steps (GRASS GIS; extent and resolution of the DEM)
    # ------------------------------------------------------------------

    grass_session(ws, loc='loc_afor', srs=dem)

    from glass.it.rst import rst_to_grs, grs_to_rst
    from glass.it.shp import shp_to_grs
    from glass.rst.surf.grs import slope
    from glass.dtt.rst.torst import grsshp_to_grsrst
    from glass.rst.zon.grs import region_group, rstatszonal
    from glass.rst.alg import grsrstcalc

    gdem = rst_to_grs(dem, 'dem')

    # Slope classes
    s1, s2 = rul["SLOPE_BREAKS"]
    gslope = slope(gdem, 'slope', data='percent', api='grass')
    rslope = grsrstcalc(
        f'if({gslope} < {s1}, 1, if({gslope} > {s2}, 3, 2))',
        'slope_cls'
    )

    # Eligible areas (value = polygon id)
    geli = shp_to_grs(gpkg, olyr='eligible', lyrname=eligible, asCMD=True)
    reli = grsshp_to_grsrst(geli, "cat", 'eligible_rst')

    # Forest (1) / other (0) and, for a raster map, land-use exclusion
    fst_cls = rul["LULC_FOREST"]

    if lulc_isrst:
        glulc = rst_to_grs(lulc, 'lulc')

        isexcl = " || ".join([f'{glulc} == {c}' for c in rul["LULC_EXCLUDE"]])
        reli = grsrstcalc(
            f"if({isexcl}, null(), {reli})", 'eligible_lulc'
        )

        isfst = " || ".join([f'{glulc} == {c}' for c in fst_cls])
        rfst = grsrstcalc(f"if({isfst}, 1, 0)", 'forest')

    else:
        fwhr = " OR ".join([f"{lulc_col}={c}" for c in fst_cls])

        if _feat_count(lulc, fwhr):
            gfst = shp_to_grs(lulc, olyr='forest_shp', asCMD=True, whr=fwhr)
            rfst0 = grsshp_to_grsrst(gfst, 1, 'forest_rst')
            rfst = grsrstcalc(f"if(isnull({rfst0}), 0, 1)", 'forest')
        else:
            rfst = grsrstcalc("0", 'forest')

    # 6) Fuel-break strips of category FGC_ELEV: keep only inside the
    #    elevation range
    fgc_elev = rul.get("FGC_ELEV")

    if fgc and fgc_elev is not None and fgc_elev in rul["FGC"]:
        e1, e2 = rul["FGC_ELEV_RANGE"]
        ewhr = f"{fgc_col}='{fgc_elev}'"

        if _feat_count(fgc, ewhr):
            gfe = shp_to_grs(fgc, olyr='fgc_elev', asCMD=True, whr=ewhr)
            rfe = grsshp_to_grsrst(gfe, 1, 'fgc_elev_rst')

            reli = grsrstcalc((
                f"if(isnull({rfe}), {reli}, "
                f"if({gdem} >= {e1} && {gdem} <= {e2}, {reli}, null()))"
            ), 'eligible_fgc')

    # 7) Contiguous regions: minimum size and forest share
    regions = region_group(reli, 'regions')

    npx = rstatszonal(regions, regions, 'count', 'reg_npx')
    npx_ok = grsrstcalc(
        f"if({npx} < {minpx}, null(), {npx})", 'reg_npx_ok'
    )

    npx_fst = rstatszonal(regions, rfst, 'sum', 'reg_forest_npx')

    pfst = grsrstcalc(
        f'(double({npx_fst}) / double({npx_ok})) * 100', 'reg_forest_perc'
    )

    fst_ok = grsrstcalc(
        f'if({pfst} <= {rul["MAX_FOREST_PERC"]}, 1, 0)', 'reg_forest_ok'
    )

    result = grsrstcalc(f'{rslope} * {fst_ok}', 'afor_result')

    grs_to_rst(result, output, as_cmd=True, nodata=nodata, dtype='uint8')

    return output
