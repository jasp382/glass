Afforestation / reforestation pre-analysis
==========================================

`glass.ete.afor.preanls.afor_preanalysis`

Automatic identification of the land with potential for afforestation or
reforestation, for carbon-market projects. Given one or more areas of interest
(a municipality, properties, common land - *baldios*), the procedure removes the
land where a plantation is not possible and classifies what remains by slope.

The result is a **pre-analysis**: it reduces the area to look at, but each
candidate area must still be checked by an analyst (see the
[manual verification protocol](afforestation_manual_protocol.md)).

## Context

The procedure was developed in 2025 in a collaboration with
**Sylvestris Atlantica**, a company that develops afforestation projects for the
voluntary carbon market in Portugal and Spain. The company's analysts did the
pre-analysis by hand in QGIS; this workflow automates the steps that can be
done with open data. The collaboration did not continue; the code was moved from
a Jupyter notebook (`pre_anls.ipynb`) into GLASS so that it can be reused.

Changes from the original notebook:

* Parameters instead of hard-coded paths; rules (class codes, limits) in
  `glass.ete.afor.rules`, overridable with a JSON file or a dict.
* Any number of exclusion layers (`excl`), with an optional filter per layer.
  The notebook only had the IFAP investment projects.
* Coordinate systems are checked before starting (all inputs in the same
  projected system, in metres).
* Empty layers no longer break the run (no FGC of category 8, no forest
  polygons, no roads in OSM).
* The forest share is computed with a 0/1 forest raster and a zonal sum, so
  areas with no forest at all are kept (share 0 %).
* The filter of FGC category 8 is done in one raster expression
  (the notebook used three steps: map calculation, `r.null` twice).
* The PostgreSQL database gets an `afor_` prefix, so that it does not replace a
  database with the same name as the output file.

## Exclusion criteria

Criteria agreed with the company and how they are covered:

| Criterion | Implementation |
|---|---|
| Urban / artificial areas | Land-use classes in `LULC_EXCLUDE`; roads from OSM with buffer |
| Agricultural land | Land-use classes in `LULC_EXCLUDE` |
| Water bodies, beaches, bare rock (rocky outcrops) | Land-use classes in `LULC_EXCLUDE` |
| Fuel-break strips (FGC) of the municipal plan (PMDFCI), except categories 8, 9, 11 and 14 | Vector erase of the other categories |
| FGC category 8 only between 60 and 126 m | Raster filter with the DTM (`FGC_ELEV`, `FGC_ELEV_RANGE`) - see [open questions](#open-questions) |
| ICNF primary fuel-break network | Exclusion layer (`excl`) |
| Active investment projects (IFAP) | Exclusion layer (`excl`) |
| Forest occupation above 10 % | Forest share of each contiguous area (`LULC_FOREST`, `MAX_FOREST_PERC`) |
| Plantation area below 1 ha | Vector filter after the erase and raster filter of the final areas (`MIN_AREA`) |
| Slope above 35 % (not a strict rule, depends on the surroundings) | Not excluded: the output is classified in 3 slope classes |

Information listed by the company but **not implemented** (check by hand, or add
as exclusion layers when they are mandatory exclusions):

* Natura 2000 network (ZPE, ZEC/SIC) and other classified areas;
* Habitats (Annex I of the Habitats Directive), mainly priority habitats;
* National forests (*Matas Nacionais*, forest regime - REFLOA);
* Vegetation taller than 2 m (canopy height = DSM - DTM, from the DGT LiDAR
  models). It could be added to the forest raster; the rule (excluded, or
  counted as forest) was not defined.

## Input data

All layers must be in the same projected coordinate system, in metres
(EPSG:3763 - PT-TM06/ETRS89 in Portugal), and clipped to the study area.

| Parameter | Data | Source |
|---|---|---|
| `aoi` | Areas of interest (polygons): municipality, properties, *baldios*, or both | Client / CAOP |
| `lulc` + `lulc_col` | Land use: COS 2018/2023 (vector, level 4) or COSc (raster) | DGT |
| `dem` | Digital terrain model, 2 m | DGT - LiDAR digital relief models (<https://cdd.dgterritorio.gov.pt/dgt-fe/catalogos/colecoes?filter=LiDAR+-+Modelos+Digitais+do+Relevo>) |
| `fgc` + `fgc_col` | Fuel-break strips (FGC) of the PMDFCI, with the category column (e.g. `DESC_FGC`) | Municipality / ICNF (<https://www.icnf.pt/florestas/gfr/gfrplaneamento/gfrplanos/pmunicipal>) |
| `osm` | OpenStreetMap extract (`.pbf`) | Geofabrik, BBBike... |
| `excl` | Polygons excluded entirely: active IFAP investment projects, ICNF primary fuel-break network... | IFAP, ICNF geoportal |

Other layers that are useful for the manual verification: Natura 2000, habitats
(<https://www.icnf.pt/conservacao/redenatura2000/habitatsanexoidadiretivahabitats>),
national forests, burnt areas, DSM (2 m, DGT).

The land-use codes in the rules must have the same format as `lulc_col`. The
default COS rules use level-4 codes as integers (`1111`); some editions of COS
store them as text (`'1.1.1.1'`). In that case, give your own rules (JSON) with
the codes in the right format.

## Procedure

```mermaid
flowchart TD
    A[Areas of interest] --> E
    OSM[OpenStreetMap] -->|roads + buffer| E
    FGC[FGC - PMDFCI] -->|categories not in 8, 9, 11, 14| E
    X[Exclusion layers - IFAP, primary network] --> E
    L[Land use] -->|LULC_EXCLUDE, vector map| E
    E[Erase - PostGIS] --> M[Areas >= 1 ha]
    M --> R[Rasterise - DTM resolution]
    L -->|LULC_EXCLUDE, raster map| R
    FGC -->|category 8 outside 60-126 m| R
    R --> G[Contiguous regions - r.clump]
    G --> F1[Regions >= 1 ha]
    F1 --> F2[Forest share <= 10 %]
    DTM[DTM] --> S[Slope classes]
    F2 --> O[Result]
    S --> O
```

**Vector steps (PostgreSQL/PostGIS)**

1. A new database is created (`afor_<output>` or `dbname`; replaced if it exists).
2. **Roads:** the OSM data is imported and the roads are extracted with the
   OSM2LULC module 2 (`glass.ete.otol.vec.module_2`, Urban Atlas nomenclature).
   Each road gets a buffer based on its `width`, its `lanes` or the distance to
   the nearest buildings.
3. **Fuel-break strips:** the strips whose category is not in `FGC`
   (8, 9, 11, 14) are imported and dissolved.
4. **Exclusion layers** are imported (with their filters).
5. **Land use (vector):** the polygons with classes in `LULC_EXCLUDE` are imported.
6. Every layer above is erased from the areas of interest (`st_pgerase`). Big
   polygons (roads, strips) are split with `ST_Subdivide` first, which makes the
   erase much faster.
7. Only the parts with at least `MIN_AREA` (1 ha) are kept.

At this point the areas of interest are split by the landscape elements removed
(roads, rivers, strips...). Without cadastre, these pieces are treated as
"properties".

**Raster steps (GRASS GIS, with the extent and resolution of the DTM)**

8. **Slope** in percent, classified: < 35 % = 1; 35-60 % = 2; > 60 % = 3.
9. The areas from step 7 are rasterised (value = polygon id).
10. **Land use (raster):** cells with classes in `LULC_EXCLUDE` are removed.
11. **Forest raster:** 1 for classes in `LULC_FOREST`, 0 for the others.
12. **FGC category 8:** inside these strips, only the cells with DTM elevation
    between 60 and 126 m are kept.
13. **Contiguous regions** of eligible cells (`r.clump`, diagonal neighbours).
14. Regions smaller than `MIN_AREA` (number of DTM cells in 1 ha) are removed.
15. **Forest share** of each region (forest cells / region cells x 100);
    regions above `MAX_FOREST_PERC` (10 %) get value 0.
16. Result = slope class x forest filter, exported as GeoTIFF (`uint8`).

## Output

| Value | Meaning |
|---|---|
| 0 | Area with more than 10 % of forest (not eligible, kept for reference) |
| 1 | Eligible, slope below 35 % |
| 2 | Eligible, slope between 35 % and 60 % |
| 3 | Eligible, slope above 60 % |
| 4 (NoData) | Not eligible (excluded or smaller than 1 ha) |

Intermediate data, in the workspace folder (by default a new folder next to the
output):

* `<output>.gpkg` - areas left after the vector steps (layer `eligible`);
* `loc_afor/` - GRASS location with all the intermediate rasters
  (`slope_cls`, `forest`, `regions`, `reg_forest_perc`...);
* the PostgreSQL database, with every intermediate table (`aoi_v1`, `aoi_v2`...).

To get polygons for the manual verification, convert the result to vector
(e.g. `r.to.vect` in the GRASS location, or *Polygonize* in QGIS) and dissolve by
value.

## Rules

`rules='cos'` (default) or `rules='cosc'` select the built-in sets in
`glass.ete.afor.rules`. A JSON file or a dict can replace any value; only
`LULC_EXCLUDE` and `LULC_FOREST` are mandatory, the other keys take the
default values:

```json
{
    "LULC_EXCLUDE"    : [100, 211, 212, 213, 500, 610, 620],
    "LULC_FOREST"     : [311, 312, 313, 321, 322, 323],
    "FGC"             : [8, 9, 11, 14],
    "FGC_ELEV"        : 8,
    "FGC_ELEV_RANGE"  : [60, 126],
    "SLOPE_BREAKS"    : [35, 60],
    "MAX_FOREST_PERC" : 10,
    "MIN_AREA"        : 10000
}
```

**COS 2018/2023 (`cos`)** - level-4 codes

* `LULC_EXCLUDE`: the artificial classes (1xxx), agriculture (2xxx), pastures
  (3111, 3121), the bare classes 7111, 7112 and 7121, wetlands (8xxx) and
  water (9xxx).
* `LULC_FOREST`: forest classes 5111 to 5123.
* All the other classes are **eligible**, namely shrubland (6xxx) and
  agroforestry systems (4xxx).

**COSc (`cosc`)**

* `LULC_EXCLUDE`: 100, 211, 212, 213, 500, 610, 620.
* `LULC_FOREST`: 311, 312, 313, 321, 322, 323.

Check the codes against the legend of the COS or COSc edition you use.

## Requirements

* PostgreSQL with PostGIS (`glass/cons/con-postgresql.json` configured; the user
  must be able to create databases);
* GRASS GIS 8 (`grass` in the PATH);
* GDAL/OGR (`ogr2ogr`) and the GLASS dependencies.

## Usage

```python
from glass.ete.afor.preanls import afor_preanalysis

afor_preanalysis(
    aoi      = '/data/study_area/roi.shp',
    lulc     = '/data/study_area/cosc_2023.tif',
    dem      = '/data/study_area/mdt_2m.tif',
    output   = '/data/study_area/out/preanls.tif',
    fgc      = '/data/study_area/fgc_pmdfci.shp',
    fgc_col  = 'DESC_FGC',
    osm      = '/data/study_area/osm.pbf',
    excl     = {
        '/data/study_area/ifap_projects.shp' : None,
        '/data/study_area/rede_primaria.shp' : None,
    },
    rules    = 'cosc',
)
```

With the vector COS:

```python
afor_preanalysis(
    aoi='/data/roi.shp', lulc='/data/cos2023.gpkg', lulc_col='COS23_n4_C',
    dem='/data/mdt_2m.tif', output='/data/out/preanls.tif', rules='cos', ...
)
```

Run time depends mostly on the DTM size (2 m cells: 2 500 cells per hectare)
and on the number of roads and strips to erase.

## Open questions

* **FGC category 8 "from 60 to 126 m".** The notebook and the written procedure
  read this as **terrain elevation** (DTM between 60 and 126 m). In the PMDFCI,
  category 8 is the *primary network* of fuel-break strips (about 125 m wide),
  so the rule may instead mean the **distance to the strip axis** (keep only the
  outer part of the strip, from 60 to 126 m). Confirm before using the results;
  the elevation range can be changed in the rules (`FGC_ELEV_RANGE`) or the
  filter switched off (`"FGC_ELEV": null`). The manual protocol also says that
  category 8 is only eligible where it does not overlap the ICNF primary network.
* **Slope above 35 %** is not a strict exclusion; the classes are an aid to the
  analyst.
* Recent clear-cuts, natural regeneration and burnt areas (eligible) cannot be
  identified with COS/COSc alone; see the manual protocol.

## See also

* [Manual verification protocol](afforestation_manual_protocol.md) - layers,
  buffers, eligibility criteria and attribute table used by the analysts.
* `glass.ete.otol` - OSM2LULC (roads module).
* `glass.gp.ovl.sql.st_pgerase` - erase in PostGIS.
