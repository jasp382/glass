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


## Open (found while documenting the remaining packages)

Not fixed: these were only recorded while writing the docstrings. The docstrings describe the intended behaviour.

- `glass/cons/sat.py` `obtain_token`: returns a tuple (token_or_json, response) always; annotated as dict.
- `glass/cons/sqlite.py` `sqtypes_from_df`: calls pnd_map_sqtypes(type_)(...) with undefined type_ (NameError).
- `glass/wenv/grs.py` `start_grass_win_exisLocation`: uses grassBin (may be None) instead of grassbin.
- `glass/prj/__init__.py` `proj(api='ogr2ogr_SQLITE')`: uses undefined _sql (builds sql but sends _sql).
- `glass/prj/__init__.py` `proj(api='pandas')`: writes the original df instead of the reprojected newDf.
- `glass/stats/zonal.py` `statistics_by_line_feat`: docstring says max/min but code expects 'minimum'/'maximum'; feature loop never closes the datasource, and value is undefined for unknown statistic.
- `glass/pd/split.py` `df_split(nrows=...)`: returns a float number of parts when the division is exact (np.array_split needs an int); use math.ceil.
- `glass/pd/stats.py` `get_intervals`: raises UnboundLocalError for an unknown method.
- `glass/sql/bkup.py` `dump_tbls`: `user, host, port = condb["USER"], host=condb["HOST"], condb["PORT"]` is a chained assignment that unpacks 2 values into 3 names (ValueError).
- `glass/sql/db.py` `create_sqlitedb`: `except Error` uses an undefined name; `conn` may be unbound in `finally`.
- `glass/sql/db.py` `drop_db_like`: the shell loop is malformed (`do;` and missing `psql`).
- `glass/sql/col.py` `trim_char_in_col`: the query uses colsToSelect (a list) instead of cols_to_select; nothing is returned.
- `glass/sql/col.py` `substr_to_newcol`: f"UPDATE {table,}" formats a tuple into the SQL.
- `glass/sql/tbl.py` `del_tables`: `ts = ', '.join(lt)` runs before the loop that defines `lt` (NameError) — tables are never dropped.
- `glass/sql/tbl.py` `replace_null_with_other_col_value`: COALESCE with a single argument (works, but is just the column).
- `glass/sql/q/split.py` `split_table_by_col_distinct and glass/sql/q/exct.py run_query_for_values_in_col`: values come from .tolist() (scalars) but are read as row[0]/value[0].
- `glass/sql/q/time.py` `ID_rows_with_temporal_proximity_by_entities`: same problem (hourRows[i][0]); `dif` is unbound when an entity has a single row.
- `glass/sql/q/exct.py` `rows_notin_q`: the query references {tblB}/{fldB} placeholders that are never formatted (KeyError).
- `glass/sql/q/count.py` `count_by_periods_with_certain_duration, count_by_groupcols_and_periods`: use DataFrame.append (removed in pandas 2.0).
- `glass/sql/q/count.py` `count_by_groupcols_and_periods`: the loop variable `i` of the list comprehension shadows the counter; nothing is returned.
- `glass/sql/q/mean.py` `meandays_by_entity`: reads day[0] from scalar values.
- `glass/sql/q/mean.py` `matrix_od_mean_dist_by_group`: passes pgTable= to shp_to_psql, which has no such parameter (tnames).
- `glass/tbl/grs.py` `add_table`: with asCMD False the Module is created but never run (missing run_=False + call, or run directly).
- `glass/tbl/joins/sql.py` `join_by_intersect`: the intersection test hard-codes `ta.geom`/`tb.geom` instead of geom_a/geom_b.
- `glass/tbl/col.py` `filename_to_col`: calls update_cols(table, {new_field: name}) with 2 args; update_cols needs (table, upcol, nval) -> TypeError. Also add_fields uses default api='ogr', which expects OGR types not 'varchar(50)'.
- `glass/tbl/joins/__init__.py` `join_fields`: `df_epsg(ishp)` passes the boolean instead of the DataFrame (should be df_epsg(mdf)).
- `glass/tbl/joins/__init__.py` `joinLines_by_spatial_rel_raster`: `os.path.dirname(mainLines, 'tmp_dt')` -> TypeError (should be os.path.join(os.path.dirname(mainLines), 'tmp_dt')).
- `glass/tbl/joins/__init__.py` `nton_to_table`: tbl_to_obj(rel_t, rel_sheet) passes the sheet positionally (check tbl_to_obj signature; should be sheet=rel_sheet).
- `glass/tbl/tm.py` `randomtime_to_shprows.get_day`: uses rdn.randint(m, ndays) (month as lower bound) instead of rdn.randint(s.day, ndays).
- `glass/tbl/xls/charts.py` `barchart_in_xls_from_df`: uses `false` (NameError; should be False); writer.save() removed in pandas 2 (use writer.close()).
- `glass/tbl/xls/sanitize.py` `replace_char`: `changes[fid][col].update(...)` should be `changes[fid].update(...)`; tbl_to_obj is called with sheet_name= (check kwarg name, elsewhere sheet=).
- `glass/tbl/xls/sanitize.py` `split_attr`: str_lst undefined when interest_column is missing in a row.
- `glass/tbl/xls/fm.py` `xls_to_dict_ktuple`: `__xls = xlrd = open_workbook(xls)` (NameError; should be xlrd.open_workbook).
- `glass/tbl/xls/anls.py` `(Python 2 leftovers)`: `[..] + dict.keys()`, `.sort()` on dict views and `dict.values().count()` fail in Python 3 (frequencies_by_place, frequencies_by_entity_attr, frequencies_table); frequencies_by_place filter loop compares against the last `val_filter` instead of filters_map[col_filter]; run_freq_by_place_by_sheet uses undefined `output` (parameter is output_fld); frequencies_by_entity_attr maps count->value inverted (entities_countv[entities_count] = countv loses ties).
- `glass/tbl/xls/transform.py` `transpose_groups_in_sheets`: Python 2 leftovers (`position_var.values().sort()`, `dict.keys()[0]`).
- `glass/tbl/xls/transform.py` `groups_to_lines`: returns error strings instead of raising.
- `glass/dtt/cp/__init__.py` `copy_feat`: indentation bug, only the last feature of the loop is created (SetField/CreateFeature are outside the for loop).
- `glass/dtt/filter/__init__.py` `sel_by_loc`: calls copy_feat(..., gisApi='ogrlyr') but the parameter is `api` -> TypeError.
- `glass/dtt/mge/__init__.py` `shps_to_shp (api='psql')`: `if not dbname: create_pgdb(dbname)` creates a database named None.
- `glass/dtt/rst/torst.py` `shp_to_rst (api grass/pygrass)`: calls grsshp_to_grsrst(..., api="grass") but the parameter is `cmd` -> TypeError.
- `glass/dtt/rst/torst.py` `bands_to_rst`: missing space in "-b {}" "-co COMPRESS=DEFLATE" -> "-b 1-co ..." invalid command.
- `glass/dtt/rst/dtype.py` `conv_rst_dtype`: place_nodata other than '<...' leaves `exp` undefined; int(None) fails when the raster has no NoData.
- `glass/dtt/rst/dtype.py` `force_dtype`: `file_format[0] == 0` should be `== '.'` (always adds an extra dot).
- `glass/dtt/rst/toshp.py` `rst_to_polyg (api='qgis')`: processing.runalg is QGIS 2 API.
- `glass/gp/gen/__init__.py` `dissolve (api='qgis')`: processing.runalg is QGIS 2 API.
- `glass/gp/neigh.py` `find_neighbords_cells`: cell height uses (minx - minx) (always 0) — harmless but likely meant minx - minx of another corner.
- `glass/gp/cnv/grs.py` `v_to_lines (as_cmd=True)`: runs `v.in.ogr` instead of `v.to.lines`.
- `glass/gp/cnv/__init__.py` `feat_to_pnt`: opens the input with the driver of the output (drv_name(outPnt)); `geomcol` and `api` are unused.
- `glass/gp/ovl/pntint.py` `direct_intersection`: PQ adds PA_X and MQ subtracts PA_Y, while df_direct_intersection adds pntAY / subtracts pntAY (M=X, P=Y); the scalar version looks wrong (check lateral_intersection too).
- `glass/gp/ovl/grs.py` `grsintersection (cmd=True)`: "atype=area," has a stray comma.
- `glass/gp/prox/bfing/__init__.py` `buffer_shpFolder`: default __api='ogr' is not an option of _buffer -> ValueError.
- `glass/rst/direct.py` `angrst_from_pnt (and probably bearing_from_pnt/dist_from_pnt)`: column index built with np.arange(0, idxcols.shape[0]) (rows) — wrong for non-square rasters.
- `glass/rst/alg.py` `cells_with_changes_to_null`: each step compares grst[i-1] with grst[i] instead of chaining the previous result, so only the last pair decides.
- `glass/rst/rmp.py` `resample_by_majority`: `if type(refrst) == gdal.Dataset: refsrc = gdal.Open(refrst)` is inverted (opens only when it is already a Dataset); same for valrst.
- `glass/ind/pop/__init__.py` `points_by_polutation`: uses units_df[count_pnt] (None by default) instead of units_df[cpnt] -> KeyError.
- `glass/ind/pop/sql.py` `points_by_pop`: SQL hard-codes `freg_pop` instead of pop_tbl; meantime_to_pnt and areaperc_by_polygon are hard-coded to a specific schema (bgri, cos2018).
- `glass/cls/txt/cls.py` `predict_fm_mdl`: NaiveBayes branch predicts on data[txtCol] (unfiltered) and writes to data instead of classDf; with a file path in `data` it fails (str has no .loc).
- `glass/cls/txt/san.py` `get_stop_words`: invalid escape sequences '\s', '\S', '\w' in SQL string literals (SyntaxWarning). **Fixed** in this branch by escaping the backslashes; the strings are unchanged.
- `glass/acq/stl/apis.py` `TokenManager.force_refresh`: calls self.get_token(force_refresh=True) but get_token takes no arguments -> TypeError.
- `glass/mob/grsete/anls.py` `run_close_facility`: calls pnts_to_net(..., pntlyr=2) but glass.mob.grstbx.vnet.pnts_to_net has no 'pntlyr' parameter -> TypeError.
- `glass/mob/grstbx/mtx.py` `prod_matrix`: calls pnts_to_net(..., asCMD=asCmd) but the parameter is 'ascmd' -> TypeError.
- `glass/mob/ors/__init__.py` `matrix_od`: on error returns rsp.ext (AttributeError; should be rsp.text).
- `glass/mob/osrm.py` `route`: lat_d uses .replace(',', ',') (no-op; should be '.').
- `glass/ete/hydro/hidricbalance.py` `hidric_balance`: uses undefined names (file_insolacao, rst_textura) instead of the insolation/texture parameters -> NameError.
- `glass/esri/tbl/joins.py` `join_table_with_tables`: calls join_table(table, idTable, tbl, field, fld_to_f_tbl=...) which does not match join_table(inshp, jshp, pk, fk, cols) -> TypeError.
- `glass/esri/rst/surf.py` `vertente_profile and inverso_topografico`: broken legacy code (undefined `mdt`, `workspace`, `saida`; typo MakeRasterLayer_managemnet; `workspace ++ "..."`).
- `glass/esri/prop/cols.py` `type_fields`: references Python 2 `unicode`.
