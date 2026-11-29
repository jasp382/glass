# Known bugs

## Fixed (branch `bugfixes`)

The problems below were found while documenting the core packages and have
been fixed.

- `glass/pys/scrap.py` (`get_text_in_html`, `get_text_in_CssClass`): use `urllib2` (Python 2); fail in Python 3. Replace with `urllib.request` or `requests`.
- `glass/pys/tm.py` `now_as_unix`: `r = unix if not retnotunix else unix, now.strftime(...)` always returns a tuple (operator precedence). Intended: `(unix, now_str) if retnotunix else unix`.
- `glass/pys/tm.py` `day_to_intervals`: `range(MINUTES_FOR_DAY / interval_period)` passes a float to `range` in Python 3 (TypeError). Use `//`.
- `glass/pys/sampling.py` `split_binparray_randomly`: non-selected cells are taken `where=res == 0`, which assumes NoData/background is 0.
- `glass/pys/oss.py` `identify_groups`: the source path is rebuilt as `<name><splitStr><group>`, which is only correct when `groupPos=1`.
- `glass/pys/oss.py` `onFolder_rename`: with `only_files=True, only_folders=True` the variable `files` is never defined (NameError).
- `glass/pys/zzip.py` `tar_compress_folder`: `code, out, err = execmd(cmd)` but `execmd` returns a single string (ValueError on unpacking).
- `glass/pys/web.py` `get_file_via_scp`: result is computed but nothing is returned.
- `glass/prop/chunk.py` `find_chunksize`: the function is unfinished (ends after computing the ROI size in pixels) and returns `None`.
- `glass/prop/ext.py` `get_ext`: leaves two debug `print` calls.
- `glass/prop/df.py` `raster_formats`: `'ecw'` lacks the leading dot, so `.ecw` files are not recognised as rasters.
- `glass/prop/feat/bf.py` `get_buffer_radius`: with `isFile=True`, `drv_name` is not imported and the opened source is stored in `bfshp` but `bfShp.GetLayer()` is called (NameError/AttributeError).
- `glass/prop/feat/bf.py` `bf_prop`: `ogr` is used but never imported.
- `glass/prop/feat/bf.py` `getBufferParam`: `Y = 'y' if 'x' in inArea ...` tests `'x'` instead of `'y'`.
- `glass/prop/feat/__init__.py` `get_cntr_bnd`: calls `shp.Destroy()` also when `shp` is a geometry passed by the caller, destroying it.
- `glass/prop/gql.py` `tbl_ext`: returns `[left, bottom, right, top]`, while `glass.prop.ext.get_ext` returns `[left, right, bottom, top]`.
- `glass/prop/prj.py` `shp_epsg`: leaves two debug `print` calls.
- `glass/prop/prj.py` `shp_epsg`/`glass/prop/img.py` `rst_epsg`: `proj.IsProjected` is used without calling it (always truthy).
- `glass/prop/rst.py` `get_percentage_value`, `percentage_nodata`: call `get_nodata(rst, gisApi='gdal')`, but `get_nodata` has no `gisApi` parameter (TypeError).
- `glass/prop/sql/__init__.py` `cols_type`: renames keys of `coltypes` while iterating over it (RuntimeError when a column name is a reserved word).
- `glass/prop/sql/__init__.py` `lst_tbl` with `api='sqlite'`: the `basename` filter uses `table_name`, which does not exist in `sqlite_master` (should be `name`).
- `glass/it/__init__.py` `db_to_tbl`: `elif os.path.isdir(outTbl) and not outTbl` should test `not outTblF`.
- `glass/it/cubes.py` `gtifs_to_cube`: `isinstance(geotifs, str) == str` is always False, so a folder is never listed; with `featname=None`, `len(featname)` raises TypeError.
- `glass/it/parq.py` `xlsx_to_parquet`: returns `None` for empty sheets, which breaks `ok, msg = fut.result()` in `xlsxs_to_parquet`.
- `glass/it/shp.py` `foldershp_to_foldershp`: output name is built as `f'{name}.{ff}'` where `ff` already starts with a dot (`name..gpkg`).
- `glass/pys/num.py` `get_minmax_fm_seq_values`: `np.array(np.split(...))` builds a ragged array, which NumPy >= 1.24 rejects (ValueError) when runs have different lengths.

Imports to missing code fixed in the same pass:

- `glass/acq/stl/__init__.py`: removed the unused module-level import of
  `APISentinel`, which made `import glass.acq.stl` fail.
- `glass/dtt/rst/__init__.py` (`comp_bnds`): `glass.prop.img.img_stats` did
  not exist; added it.
- `glass/gp/cnv/__init__.py`, `glass/dtt/rst/torst.py`: `shp_ref` ->
  `glass.prop.prj.shp_sref`.
- `glass/esri/lyout/fmfile.py`, `glass/esri/lyout/tbx/wmap.py`,
  `glass/esri/rst/proc.py`, `glass/esri/rst/view.py`: `get_filename(x)` /
  `get_fileformat(x)` -> `fprop(x, 'fn')` / `fprop(x, 'ff')`.
- `glass/esri/sample.py` (`fishnet`): `glass.prop.ext.get_extent` ->
  `glass.esri.prop.feat.get_ext`; `rst_ext` no longer receives `gisApi`.
- `glass/esri/stats/correlation.py`: `glass.fm.rst.toarray_varcmap` ->
  `glass.esri.rd.rst.rst_to_array`.

## Resolved in the open-issues pass

The 43 imports that still pointed to missing code were resolved by
removing or moving that code:

- `ete/osm2lulc` removed (`ete/otol` is the maintained implementation).
- ArcMap-era code moved to `legacy/arcmap/` (see `legacy/README.md`).
- `sql/q/mean.py`: `meanday_of_periods_by_entity` removed.
- `wg/gsrv`: rewritten for the GeoServer 3.0 REST API. This also fixed the
  bugs of the previous version: temporary XML files written to a missing
  `tmpxml` folder (`shp_to_store`), arguments in the wrong order
  (`pgtbls_to_lyr`), an undefined name (`del_lyr`), a dict iterated as a
  list (`add_style_to_layers_basename`), `create_style2` always reporting
  failure, `lst_lyr` failing with no layers, and the Django `FeatureInfo`
  view sending a WMS request to the WFS endpoint.

`docs/MODULES.md` now reports no imports to missing code.
