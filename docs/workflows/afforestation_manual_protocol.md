Afforestation pre-analysis - manual verification protocol
=========================================================

Protocol used by the analysts of Sylvestris Atlantica to check, in QGIS, the
candidate areas for afforestation / reforestation projects (carbon market).
It complements the automatic procedure
([afforestation_preanalysis.md](afforestation_preanalysis.md)): the automatic
step narrows the search; this protocol decides, area by area, what is eligible.

Kept in GLASS for reference. Terms in Portuguese are kept where they name
official data or plans.

## 1. Open data to load

* FGC - fuel-break strips (*Faixas de Gestão de Combustível*, PMDFCI);
* RPA - network of water points (*Rede de pontos de água*, PMDFCI);
* ICNF primary fuel-break network (*Rede Primária*);
* Existing investment projects (IFAP);
* Habitats (Annex I of the Habitats Directive);
* REFLOA - forest regime (*Regime florestal*, includes national forests);
* ZPE - special protection areas (Natura 2000, birds);
* ZEC - special areas of conservation (Natura 2000, habitats);
* SIC - sites of community importance;
* Classified areas (protected areas);
* Burnt areas (last 10 years);
* DGT orthophotos (false colour);
* Sentinel-2 images (false colour, for recent burnt areas);
* Military maps (*Cartas militares*, IGeoE);
* Archaeological sites.

## 2. Digitising and buffers

Elements digitised by photo-interpretation (or taken from the maps) and the
minimum buffer removed around each one:

| Element | Minimum buffer |
|---|---|
| Roads and tracks (photo-interpretation) | 2 m; 6 m if it gives access to wind turbines |
| Watercourses (military map) | 5 m; 10 m if permanent, not navigable; 50 m if permanent and navigable |
| Power lines (when not already in the FGC layer) | 10 m |
| Geodetic marks (military map) | 15 m |
| Archaeological sites (archaeological portal) | 50 m |
| Water points | 20 m; 30 m if in the PMDFCI |
| Wind turbines | 30 m |
| Houses / ruins | 50 m |

The automatic procedure only removes the roads of OpenStreetMap (with buffers
from their width/lanes); the other elements are still digitised by hand.

## 3. Eligibility criteria

**Not eligible**

* Roads and tracks;
* Watercourses;
* Power lines (medium/high voltage);
* Water points;
* Geodetic marks;
* ICNF primary fuel-break network;
* Investment projects (measure 8.1.4) with status *act* (active) or *plinc*
  (about to start);
* FGC, except:
  * category 8, if it does not overlap the ICNF primary network;
  * category 11;
  * category 14;
* Areas with forest stands;
* Natural regeneration;
* Rocky outcrops;
* Houses or ruins;
* Recent clear-cuts: in the last **10 years**, or **6 years** in priority
  parishes (*freguesias prioritárias*).

**Eligible**

* Shrubland and uncultivated land;
* Burnt areas.

Note: the automatic procedure also keeps FGC category 9 (list agreed later:
8, 9, 11, 14).

## 4. Complementary checks

* Priority habitats;
* ZPE and ZEC (Natura 2000);
* Up-to-date cadastre (BUPi or DGT geometric cadastre);
* Protection regimes (classified areas);
* RAN (national agricultural reserve);
* REN (national ecological reserve).

## 5. Attribute table of the analysed areas

Fields of the polygon layer delivered to the company (originally described in
Spanish, for the LANDA app):

| Field | Values | Description | Type |
|---|---|---|---|
| `id` (fid) | `$id` | Identifier generated automatically | varchar |
| `id_app` | e.g. `0a5744fd` | File code in the LANDA app | varchar(17) |
| `tipo_trr_app` | `ARE` | Land to be reforested | varchar(3) |
| | `REF` | Land already reforested | |
| | `PRE` | Under study, not defined (e.g. a whole municipality or very large areas) | |
| `cod_freg` | e.g. `030601` | Parish code (DICOFRE) | varchar(6) |
| `lista_tipo` | `projeto`; `fora de projeto` | Polygons under negotiation as part of the project; allows excluding polygons without deleting them | varchar(50) |
| `lista_elemento_etiqueta` | place name (optional) | Distinguishes areas inside the same project, to filter and analyse them separately | varchar(150) |
| `tipologia` | `MUS` | Eligible: land-use change (shrubland or agricultural land; area without trees). In Spain `PST` if the land has a pasture subsidy | varchar(3) |
| | `TFI` | Eligible: reforestation after a forest fire | |
| | `TIM` | Not eligible: unproductive area (tracks, firebreaks, bare soil, priority habitats, full protection areas, FGC except 8, 11, 14) | |
| | `TOF` | Not eligible: land with forest stands | |
| | `TCR` | Not eligible: clear-cut land (10 years, or 6 in priority areas) | |
| `elege` | `0` | Not eligible (automatic for `TIM`, `TOF`, `TCR`) | varchar(1) |
| | `1` | Eligible (automatic for `MUS`, `TFI`) | |
| `atuacao` | `SAC` | Planting not started (land to be reforested) | varchar(3) |
| | `REF` | Currently reforested, work done | |
| `area_ha` | `$area / 10000` | Area in hectares (QGIS) | numeric (4 decimals) |
| `fgc` | | `DESC` and `TIPO` fields taken from the FGC layer | |
| `verificar` | `AA` | Burnt area | |
| | `RN` | Natural regeneration | |
| | `MT` | Shrubland | |
| | `AS` | Social area | |
| | `AF` | Rocky outcrops | |
| `observacao` | | Notes | varchar(250) |
| `geom` | | Polygon geometry | |

## 6. From the automatic result to this table

1. Run `afor_preanalysis` for the study area.
2. Convert the output raster to polygons and dissolve by value.
3. Areas with value 0 (forest above 10 %) -> `tipologia = TOF`, `elege = 0`.
4. Areas with values 1-3 -> candidates: check them with sections 2-4 and fill
   `tipologia`, `elege` and `verificar`. Slope class 3 (> 60 %) needs particular
   attention.
5. Compute `area_ha` and remove the parts below 1 ha that result from the
   manual cuts.
