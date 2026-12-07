# GLASS architecture

This document describes how the `glass` package is organised, the conventions
used across modules, and what changed in the 2026 reorganisation. The
per-module reference (every module and public function) is generated in
[`MODULES.md`](MODULES.md) by `docs/tools/gen_modules_md.py`.

## 1. Layers

Packages are arranged in layers. A package may import from its own layer or
from layers below it, never from layers above.

```
┌───────────────────────────────────────────────────────────────────────┐
│ 5. Applications        ete · fire · wg                                │
├───────────────────────────────────────────────────────────────────────┤
│ 4. Thematic analysis   mob · ind · acq · cls · smp · stats · geoviz   │
├───────────────────────────────────────────────────────────────────────┤
│ 3. Geoprocessing       gp (vector) · rst (raster) · dtt · prj · sql   │
│                        tbl · pd                                       │
├───────────────────────────────────────────────────────────────────────┤
│ 2. Data access         rd (read) · wt (write) · it (convert) · prop   │
├───────────────────────────────────────────────────────────────────────┤
│ 1. Foundations         pys (pure Python) · cons (config) · wenv       │
└───────────────────────────────────────────────────────────────────────┘
   Backend-isolated:   esri (ArcPy, Windows/ArcGIS Pro only)
```

`esri` sits apart because it depends on `arcpy`, which is only available
inside ArcGIS. It mirrors the layout of the generic packages
(`esri.rst`, `esri.gp`, `esri.tbl`, ...) so the ArcPy variant of a tool is easy
to find.

## 2. Packages

### Foundations

| Package | Purpose | Main modules |
|---|---|---|
| `glass.pys` | Pure-Python helpers with no GIS dependency: OS and files (`oss`), dates (`tm`), HTTP (`web`), compression (`zzip`), strings, colours, encoding, PDF, XML, scraping, e-mail. `glass.pys` itself holds `obj_to_lst`, `execmd`, `reduce_memory_usage`. | `oss`, `tm`, `web`, `zzip`, `char`, `clr`, `enc`, `num`, `pdf`, `sampling`, `scrap`, `xmltree`, `email` |
| `glass.cons` | Constants and connection parameters (PostgreSQL, GeoServer, API keys, OSM2LULC nomenclature). Modules read JSON files kept next to them; real credentials are git-ignored, `*_sample.json` files show the format. | `psql`, `gsrv`, `sat`, `otol`, `osm`, `esri`, `ors`, `dsn` |
| `glass.wenv` | Start and configure GIS sessions. | `grs` (GRASS GIS), `qgis` |

### Data access

| Package | Purpose | Main modules |
|---|---|---|
| `glass.rd` | Read files into Python objects (DataFrame, GeoDataFrame, NumPy array, dict). | `rd` (`tbl_to_obj`), `shp`, `rst`, `js`, `rsrc` |
| `glass.wt` | Write Python objects to files or databases. | `wt` (`obj_to_tbl`), `shp`, `rst`, `sql`, `js` |
| `glass.it` | File-to-file and file-to-database conversion ("interoperability"). | `shp`, `rst`, `db`, `osm`, `cubes`, `parq`, `pd`, `esri` (ArcGIS JSON ↔ GeoJSON) |
| `glass.prop` | Inspect data properties: formats and drivers, extent, SRS, raster metadata, columns, SQL catalogue. | `df`, `prj`, `rst`, `shp`, `ext`, `col`, `sql`, `gql` |

### Geoprocessing

| Package | Purpose | Main modules |
|---|---|---|
| `glass.gp` | Vector geoprocessing: overlay, proximity and buffers, conversion between geometry types, generalisation, cleaning, breaking lines, snapping. | `ovl`, `prox`, `cnv`, `gen`, `cln`, `brk`, `snp`, `feat`, `gobj` |
| `glass.rst` | Raster processing: map algebra, distance, reclassification, mosaics, surfaces and terrain, interpolation, satellite imagery, classification, zonal statistics. | `alg`, `dst`, `rcls`, `mos`, `surf`, `itp`, `sat`, `cls`, `zon`, `confmtx` |
| `glass.dtt` | Data transformation that changes the data model: vector ↔ raster, split, merge, copy, filter, to matrix. | `rst`, `mge`, `split`, `filter`, `toshp`, `tomtx`, `cp` |
| `glass.prj` | Define and change spatial reference systems. | `prj`, `obj`, `sql` |
| `glass.sql` | DBMS management (PostgreSQL/PostGIS, SQLite): connections, databases, tables, columns, keys, backups and analytical queries. | `c`, `db`, `tbl`, `col`, `k`, `bkup`, `q` |
| `glass.tbl` | Attribute table operations on files and GRASS (columns, joins, summaries) and Excel workbooks. | `col`, `joins`, `xls`, `attr`, `grs`, `lyr` |
| `glass.pd` | Helpers for pandas DataFrames: columns, joins, splits, aggregation, statistics. | `cols`, `joins`, `split`, `agg`, `stats`, `geom` |

### Thematic analysis

| Package | Purpose | Main modules |
|---|---|---|
| `glass.mob` | Mobility and accessibility: OD matrices, closest facility, service areas, GTFS. Engines: GRASS (`grstbx`, `grsete`), OpenRouteService, OSRM, OpenTripPlanner, Geoapify, ArcGIS REST (`mob.esri`), PostgreSQL (`sql`). | `ors`, `osrm`, `otp`, `grstbx`, `grsete`, `gtfs`, `sql`, `esri` |
| `glass.ind` | Territorial indicators (population within areas, weighted means). | `pop` (+ `pop.sql`, `pop.thrd`) |
| `glass.acq` | Data acquisition from external sources: OSM, Sentinel, Microsoft Building Footprints, Copernicus Climate, social networks. | `osm`, `stl`, `msbuild`, `climcop`, `dsn` |
| `glass.cls` | Classification support: evaluation (confusion matrices), class separability, thresholds, text classification. | `eval`, `sep`, `rst`, `txt`, `dbreaks` |
| `glass.smp` | Sampling: fishnets, random points, table samples. | `fish`, `pnt`, `obj`, `tbl` |
| `glass.stats` | General statistics: correlation, variable normalisation, zonal statistics by line. | `correlation`, `norm`, `zonal` |
| `glass.geoviz` | Support for map production: data intervals, colours, raster charts. | `di`, `clr`, `rst` |

### Applications

| Package | Purpose |
|---|---|
| `glass.ete` | End-to-end workflows built from the lower layers: OSM2LULC (`otol`), automatic classification of OSM data (`autocls`, `autosmcls`), landslide susceptibility (`lndsld`, `lri`), hydrology, validation of HRL/CAE layers, cost surfaces, afforestation potential (`afor`, see `docs/workflows`). |
| `glass.fire` | Fire applications: `api` (client for the FIRELOC REST API), `cons` (its configuration), `floc` (fire location from contributions, sun position, fuzzy methods), `photocls` (YOLO fire detection on photos). |
| `glass.wg` | Web GIS: Django helpers (`djg`), GeoServer administration through the REST API of GeoServer 3.0 (`gsrv`), SLD generation (`sld`), logs. |

## 3. Conventions

### Backend submodules

When a tool exists for several engines, the generic implementation lives in
the package `__init__.py` (or the main module) and each engine has its own
submodule with a fixed name:

| Submodule | Engine |
|---|---|
| `grs` | GRASS GIS (`grass.pygrass` / `grass.script`) |
| `sql` | PostgreSQL/PostGIS or SpatiaLite through SQL |
| `obj` | In-memory objects (GeoPandas, Shapely, OGR geometries) |
| `thrd` | Multiprocessing variant of another module |
| `esri` | ArcGIS REST services (no `arcpy`) |

Example: `glass.gp.ovl` (dispatcher and GDAL/OGR), `glass.gp.ovl.grs`,
`glass.gp.ovl.sql`, `glass.gp.ovl.obj`. ArcPy implementations go in
`glass.esri.*`, never in the generic packages.

### Lazy imports

Heavy or optional dependencies (`osgeo`, `grass`, `arcpy`, `geopandas`,
`sklearn`, `django`) are imported inside the functions that need them. This
keeps `import glass.x` cheap and lets a machine without GRASS or ArcGIS use the
rest of the package. Keep this pattern; put only standard-library and
`glass.pys` imports at module level.

For type hints that refer to these libraries, use
`from __future__ import annotations` and import them under
`typing.TYPE_CHECKING`, so annotations do not import them at run time.

### Function names

Functions follow `<input>_to_<output>` for conversions (`shp_to_shp`,
`rst_to_array`, `tbl_to_obj`) and short verbs otherwise. Common
abbreviations: `shp` vector file, `rst` raster, `tbl` table, `df` DataFrame,
`gdf` GeoDataFrame, `db` database, `grs` GRASS, `fld` folder or field
(context), `epsg` EPSG code, `ws` workspace.

### Docstrings and type hints

All functions use NumPy-style docstrings in English:

```python
def rst_to_array(r: str, flatten: bool = False, with_nodata: bool = True) -> np.ndarray:
    """
    Read a raster file into a NumPy array.

    Parameters
    ----------
    r : str
        Raster path.
    flatten : bool, default False
        If True, return a 1-D array.
    with_nodata : bool, default True
        If False, NoData cells are removed (the result is then 1-D).

    Returns
    -------
    numpy.ndarray
        Raster values.
    """
```

Parameters that historically accept `None` as "off" are typed
`bool | None = None`. Paths are `str`. Documented modules start with
`from __future__ import annotations`, so hints are never evaluated at run
time (safe on Python 3.9 and inside ArcGIS Pro); third-party types used only
in hints are imported under `if TYPE_CHECKING:`.

**Status (Nov 2026):** done for `pys`, `prop`, `rd`, `wt` and `it`
(227 functions). Bugs noticed while documenting are listed in
[`KNOWN_BUGS.md`](KNOWN_BUGS.md).

## 4. Changes in the 2026 reorganisation

Old import paths still work through `glass._compat`, which emits a
`DeprecationWarning` pointing to the new path. Imports inside the package and
in `cookbook/` were updated.

| Old path | New path | Reason |
|---|---|---|
| `glass.email` | `glass.pys.email` | No modules at the package root |
| `glass.gobj` | `glass.gp.gobj` | Geometry creation belongs to `gp` |
| `glass.pntint` | `glass.gp.ovl.pntint` | Intersections of directions |
| `glass.pys.Xml` | `glass.pys.xmltree` | Lower-case module names |
| `glass.amc.norm` | `glass.stats.norm` | One-module package |
| `glass.lyr.fld` | `glass.tbl.lyr` | One-module package |
| `glass.rst.lulc.sep` | `glass.cls.rst.sep` | Separability belongs to `cls` |
| `glass.fireapi.*` | `glass.fire.api.*` | Fire application in one package |
| `glass.firecons.*` | `glass.fire.cons.*` | Same |
| `glass.photocls` | `glass.fire.photocls` | Same |
| `glass.ete.floc.*` | `glass.fire.floc.*` | Same |
| `glass.ind.pop` | `glass.ind.pop` (now a package) | Backend submodules |
| `glass.ind.gql.pop` | `glass.ind.pop.sql` | Backend submodule naming |
| `glass.ind.thrd.pop` | `glass.ind.pop.thrd` | Same |
| `glass.ind.esri.pop` | `glass.esri.ind.pop` | ArcPy code lives in `esri` |
| `glass.web.scrap` | `glass.pys.scrap` | Duplicate (older copy removed) |
| `glass.it.pht` | `glass.it.img` | Identical duplicate removed |

Also removed: empty modules `stats/freq.py` and `tbl/clsi.py`, the empty files
`glass/osmtolulc.sqlite` and `ete/osm2lulc/osm2lulc_v15.sqlite`, a Jupyter
checkpoint copy in `acq/stl/` and `__pycache__` folders.

Fixed: 109 imports that pointed to package names from older versions
(`glass.cpu.arcg...`, `glass.to...`, `glass.fm...`, `glass.webg...`,
`glass.mng...`) were redirected to the module where the function now lives;
syntax errors in `tbl/xls/sanitize.py` (mixed tabs/spaces) and
`esri/lyout/fmfile.py` (Python 2 `print`); an undefined name in
`gp/ovl/pntint.direct_intersection`; `setup.py` only packaged the top-level
`glass` folder and now includes every subpackage and data file (an
`__init__.py` was added to `mob/sql` and `esri/lyout/tbx`, which lacked one).

> **Deployment note.** `glass.fire.cons` reads its JSON files (`rest.json`,
> `con-postgresql.json`, ...) from its own folder. On machines running the
> fire applications, move those files from `glass/firecons/` to
> `glass/fire/cons/`.

## 5. Open-issues pass (Nov 2026)

- **OSM2LULC.** `ete.osm2lulc` was removed; `ete.otol` is the only
  implementation (it uses `glass.cons.otol` and `cons/osmtolulc.sqlite`,
  which stay). The cookbook scripts `osm2lulc.py`/`osm2lulc_v2.py` were
  removed with it.
- **ArcMap code** moved to `legacy/arcmap/` at the repository root, outside
  the package (see `legacy/README.md`): `esri/lyout`, `esri/rst/zonal.py`
  and the ArcMap-only functions of `esri/rst/view.py`, `esri/rst/proc.py`
  and `esri/mob/popaccess.py`. Imports of the old `gesri` package name in
  the remaining `glass.esri` modules now point to `glass.esri`.
- **GeoServer.** `glass.wg.gsrv` was rewritten for the REST API of
  GeoServer 3.0 (also valid for 2.2x): JSON requests through one client
  (`glass.wg.gsrv.rest`), no temporary XML files, the same
  `{"status", "http", "data"}` result everywhere and optional `PATH`,
  `VERIFY` and `TIMEOUT` connection settings. `migration.py` uses the
  current functions; the Django views use the configured base URL.
- **`sql.q.mean.meanday_of_periods_by_entity`** was removed.

No import in `glass/` points to missing code any more.

## 6. Known issues and next steps

1. **Divergent copies of constants.** `cons.firerisk` and `fire.cons.firerisk`
   differ in one aspect rule (`(-2, 1)` vs `(-1, 1)`); `cons.gsrv`/`cons.psql`
   and `fire.cons.gsrv`/`fire.cons.psql` read different files. `ete.lri` uses
   `cons.firerisk`.
2. **Same function name in several modules** (52 cases), e.g. `rst_epsg` in
   `prop.img` and `prop.prj`, `get_ext` in `prop.ext` and `prop.shp`. Keep one
   and re-export it from the other.
3. **Legacy Excel stack.** `tbl/xls` uses `xlrd`/`xlwt` (`.xls` only).
   `openpyxl` / `pandas` cover `.xlsx`.
4. **Credentials in the repository.** `.pgpass` is tracked by git; remove it
   with `git rm --cached .pgpass` and change that password. Files under
   `glass/cons/*.json` are git-ignored but were present in the shared archive.
5. **`glass.pd` name.** It reads like the usual alias for pandas; a rename to
   `glass.dfs` (with a compat alias) would remove the ambiguity.
