# Legacy code

Code kept for reference only. It is **not part of the `glass` package**:
it is not installed, not tested and not covered by the documentation.

## `arcmap/`

Tools written for ArcMap (ArcGIS Desktop 10.x, Python 2). They depend on
`arcpy.mapping` (replaced by `arcpy.mp` in ArcGIS Pro) or on GLASS packages
from that period that were never ported (`glass.cpu.arcg`, `glass.to`,
`glass.fm`, `glass.maps`). The paths mirror where the code used to live:

| Legacy file | Former location |
|---|---|
| `arcmap/esri/lyout/` | `glass/esri/lyout/` (map layouts and map series with `arcpy.mapping`) |
| `arcmap/esri/rst/zonal.py` | `glass/esri/rst/zonal.py` |
| `arcmap/esri/rst/view.py` | `generate_obs_points_for_large_viewshed`, `viewshed_by_feat_class`, `viewshed_by_feat_class2` from `glass/esri/rst/view.py` |
| `arcmap/esri/rst/proc.py` | `clip_each_feature`, `clip_several_each_feature` from `glass/esri/rst/proc.py` |
| `arcmap/esri/mob/popaccess.py` | `mean_time_by_influence_area`, `mean_time_in_povoated_areas`, `population_within_point_buffer` from `glass/esri/mob/popaccess.py` |
| `arcmap/cookbook/esri/` | `cookbook/esri/map_by_col.ipynb`, `map_by_file.ipynb` |

The ArcGIS Pro equivalents of the layout tools are in `glass.esri.lyt`.
To bring a function back into GLASS, port it to ArcGIS Pro (`arcpy.mp`,
current `glass.esri` modules), add NumPy docstrings and type hints, and move
it to the matching `glass.esri` module.
