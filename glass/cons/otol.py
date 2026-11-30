"""
OSM2LULC constants
"""

from __future__ import annotations

import os

import json as js
import pandas as pd

from glass.sql.q import q_to_obj


OSM2LULC_DB = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    'osmtolulc.sqlite'
)

DB_SCHEMA = {
    "MODULES" : {
        "TABLE" : "modules",
        "ID"    : "fid",
        "NAME"  : "name"
    },
    "OSM_FEATURES" : {
        "TABLE" : "osm_features",
        "ID"    : "id",
        "KEY"   : "key",
        "VALUE" : "value"
    },
    "LULC" : {
        "TABLE" : "lulc_classes",
        "ID" : "fid",
        "CODE" : "code",
        "NAME" : "name",
        "NOMENCLATURE" : "nomenclature"
    },
    "OSM_LULC" : {
        "TABLE"  : "class_osm",
        "OSMID"  : "osm_id",
        "LULCID" : "lulc_id",
        "MODULE" : "module",
        "BUFFER" : "buffer_dist",
        "AREA"   : "area"
    }
}

OSM_TABLES = {
    'polygons' : 'multipolygons',
    'lines'    : 'lines',
    'points'   : 'points'
}

GEOM_AREA = 'geom_area'

OSM_PK   = 'ogc_fid'
OSM_GEOM = 'wkb_geometry'

OTOL_MODULE = "osm_module"
OTOL_GEOM = 'geometry'
OTOL_LULC = 'lulc'

CLASS_PRIORITY = {
    'uatlas' : [22, 21, 6, 4, 8, 7, 5, 2, 3],
    'clc' : [
        87, 86, 29, 42, 41, 26, 103, 89, 102,
        30, 28, 33, 34, 32, 35, 24, 70, 67, 38, 36
    ],
    'glob' : [101, 100, 90, 91, 92, 94, 95, 93, 96, 97, 98]
}


def osm_features() -> pd.DataFrame:
    """
    Return the OSM features with their LULC classes and OSM2LULC modules
    (``osmtags_to_lulc.json``).

    Returns
    -------
    pandas.DataFrame
        One row per OSM tag/LULC class relation.
    """

    import pandas as pd

    jf = js.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'osmtags_to_lulc.json'
    ), 'r'))

    return pd.DataFrame(jf)


def nomenclature_id(nomenclature: str) -> int:
    """
    Return the id of an OSM2LULC nomenclature.

    Parameters
    ----------
    nomenclature : str
        Nomenclature slug: ``'uatlas'``, ``'clc'`` or ``'glob'``.

    Returns
    -------
    int
        Nomenclature id, or 0 if the slug does not exist.
    """

    nom = q_to_obj(OSM2LULC_DB, (
        "SELECT fid, slug FROM nomenclatures "
        f"WHERE slug='{nomenclature}'"
    ), db_api='sqlite')

    if not nom.shape[0]:
        return 0
    
    return nom.iloc[0].fid


def classes_priority(nomid: int) -> list[dict] | int:
    """
    Return the LULC classes of a nomenclature ordered by priority (used to merge
    the results of the modules).

    Parameters
    ----------
    nomid : int
        Nomenclature id (see :func:`nomenclature_id`).

    Returns
    -------
    list of dict or int
        Records with ``fid`` and ``bigbbox``, or 0 if the nomenclature has no
        prioritised classes.
    """

    classes = q_to_obj(OSM2LULC_DB, (
        "SELECT fid, bigbbox "
        "FROM lulc_classes "
        "WHERE priority IS NOT NULL AND "
        f"nomenclature = {str(nomid)} "
        "ORDER BY priority"
    ), db_api='sqlite')

    if not classes.shape[0]:
        return 0
    
    return classes.to_dict(orient="records")



def module_osmtags(nomid: int) -> pd.DataFrame:
    """
    Return the OSM tags used by each OSM2LULC module for a nomenclature.

    Parameters
    ----------
    nomid : int
        Nomenclature id.

    Returns
    -------
    pandas.DataFrame
        Columns ``key``, ``value``, ``name`` (module), ``lulc_id``,
        ``buffer_dist`` and ``area``.
    """

    keycol  = DB_SCHEMA['OSM_FEATURES']['KEY']
    valcol  = DB_SCHEMA['OSM_FEATURES']['VALUE']
    lulcid  = DB_SCHEMA['OSM_LULC']['LULCID']
    bfcol   = DB_SCHEMA['OSM_LULC']['BUFFER']
    areacol = DB_SCHEMA['OSM_LULC']['AREA']
    module  = DB_SCHEMA['MODULES']['NAME']
    

    q = (
        f"SELECT ofeat.{keycol} AS {keycol}, "
        f"ofeat.{valcol} AS {valcol}, "
        f"jtbl.{module} AS {module}, jtbl.{lulcid} AS {lulcid}, "
        f"jtbl.{bfcol} AS {bfcol}, jtbl.{areacol} AS {areacol} "
        f"FROM {DB_SCHEMA['OSM_FEATURES']['TABLE']} AS ofeat "
        "INNER JOIN ("
            f"SELECT cosm.*, mod.{module} AS {module} "
            f"FROM {DB_SCHEMA['OSM_LULC']['TABLE']} AS cosm "
            f"INNER JOIN {DB_SCHEMA['MODULES']['TABLE']} AS mod "
            f"ON cosm.{DB_SCHEMA['OSM_LULC']['MODULE']} = "
            f"mod.{DB_SCHEMA['MODULES']['ID']} "
            f"INNER JOIN {DB_SCHEMA['LULC']['TABLE']} AS lcls "
            f"ON cosm.{lulcid} = lcls.{DB_SCHEMA['LULC']['ID']} "
            f"WHERE lcls.{DB_SCHEMA['LULC']['NOMENCLATURE']} = {nomid}"
        ") AS jtbl "
        f"ON ofeat.{DB_SCHEMA['OSM_FEATURES']['ID']} = "
        f"jtbl.{DB_SCHEMA['OSM_LULC']['OSMID']}"
    )

    return q_to_obj(OSM2LULC_DB, q, db_api='sqlite')


def tags_module2_and5(nomslug: str) -> pd.DataFrame:
    """
    Return the OSM tags of modules 2 (roads) and 5 (buffers) with their buffer
    distances.

    Parameters
    ----------
    nomslug : str
        Nomenclature slug.

    Returns
    -------
    pandas.DataFrame
        Columns ``osm_key``, ``osm_value`` and ``bfdist``.
    """

    q = (
        "SELECT clsosm.key AS osm_key, clsosm.value AS osm_value, "
        "clsosm.buffer_dist AS bfdist " 
        "FROM lulc_classes AS lcls "
        "LEFT JOIN nomenclatures AS nom "
        "ON lcls.nomenclature = nom.fid "
        "LEFT JOIN ("
            "SELECT * "
            "FROM class_osm "
            "LEFT JOIN osm_features "
            "ON class_osm.osm_id = osm_features.id"
        ") AS clsosm "
        "ON lcls.fid = clsosm.lulc_id "
        f"WHERE nom.slug = '{nomslug}' AND (clsosm.module = 2 OR clsosm.module = 5)"
    )

    return q_to_obj(OSM2LULC_DB, q, db_api='sqlite')


def get_legend(nomenclature: int, fid_col: str = 'fid', leg_col: str = 'leg') -> pd.DataFrame:
    """
    Return the legend (class id and name) of a nomenclature.

    Parameters
    ----------
    nomenclature : int
        Nomenclature id.
    fid_col : str, default 'fid'
        Name of the id column in the output.
    leg_col : str, default 'leg'
        Name of the label column in the output.

    Returns
    -------
    pandas.DataFrame
        Class ids and names.
    """

    tbl  = DB_SCHEMA["LULC"]["TABLE"]
    fid  = DB_SCHEMA["LULC"]["ID"]
    name = DB_SCHEMA["LULC"]["NAME"]
    nom  = DB_SCHEMA["LULC"]["NOMENCLATURE"]

    leg = q_to_obj(OSM2LULC_DB, (
        f"SELECT mtbl.{fid} AS {fid_col}, "
        f"mtbl.{name} AS {leg_col} "
        f"FROM {tbl} AS mtbl "
        f"WHERE mtbl.{nom}={nomenclature}"
    ), db_api='sqlite')

    return leg



def osm_feat_bylulc_class(nomenclature: str) -> pd.DataFrame:
    """
    Return the OSM features associated with each class of a nomenclature.

    Parameters
    ----------
    nomenclature : str
        Nomenclature slug.

    Returns
    -------
    pandas.DataFrame
        Class (``fid``, ``code``, ``name``, ``level``) and OSM feature
        (``osm_id``, ``osm_key``, ``osm_value``, ``geom``) columns.
    """

    q = (
        "SELECT lulc.fid, lulc.code, lulc.name, lulc.level, "
        "osmfeat.osm_id, osmfeat.key AS osm_key, osmfeat.value AS osm_value, osmfeat.geom "
        "FROM lulc_classes AS lulc "
        "LEFT JOIN nomenclatures AS nom "
        "ON lulc.nomenclature = nom.fid "
        "INNER JOIN ("
	        "SELECT cosm.osm_id, cosm.lulc_id, osmf.* "
	        "FROM class_osm AS cosm "
	        "INNER JOIN osm_features AS osmf "
	        "ON cosm.osm_id = osmf.id"
        ") AS osmfeat "
        "ON lulc.fid = osmfeat.lulc_id "
        f"WHERE nom.slug='{nomenclature}'"
    )

    res = q_to_obj(OSM2LULC_DB, q, db_api='sqlite')

    return res

