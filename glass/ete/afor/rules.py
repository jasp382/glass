"""
Classification rules of the afforestation pre-analysis.

Each rule set is a dictionary with:

``LULC_EXCLUDE``
    Land-use classes where a plantation is not possible (artificial,
    agricultural, water, beaches, bare rock...). Removed from the study area.
``LULC_FOREST``
    Forest classes. Used to compute the forest share of each area; areas with
    more than ``MAX_FOREST_PERC`` % of forest are not eligible.
``FGC``
    Categories of the fuel-break strips (Faixas de Gestao de Combustivel,
    PMDFCI) that do NOT prevent a plantation. All the other categories are
    removed. Category ``FGC_ELEV`` gets a special treatment (see below).
``FGC_ELEV``
    Category of the fuel-break strips that is only kept where the terrain
    elevation is between ``FGC_ELEV_RANGE`` (min, max), in metres.
``FGC_ELEV_RANGE``
    Elevation interval for ``FGC_ELEV``.
``SLOPE_BREAKS``
    Slope (percent) limits of the output classes: < first = 1,
    between = 2, > second = 3.
``MAX_FOREST_PERC``
    Maximum forest share (%) of an eligible area.
``MIN_AREA``
    Minimum size of an eligible area, in square metres (1 ha).
"""

from __future__ import annotations

import copy
import json

# Values shared by the two land-use maps
_COMMON = {
    "FGC"             : [8, 9, 11, 14],
    "FGC_ELEV"        : 8,
    "FGC_ELEV_RANGE"  : [60, 126],
    "SLOPE_BREAKS"    : [35, 60],
    "MAX_FOREST_PERC" : 10,
    "MIN_AREA"        : 10000,
}

# COS 2018 / COS 2023 (DGT), level 4 codes (e.g. 1111 = 1.1.1.1)
COS_RULES = {
    "LULC_EXCLUDE" : [
        1111, 1112, 1121, 1122, 1211, 1212, 1221, 1311, 1321, 1322,
        1323, 1324, 1331, 1341, 1411, 1412, 1413, 1421, 1431, 1441,
        1442, 1451, 1452, 1461, 1511, 1512, 1521, 1522, 1523, 1531,
        1532, 1541, 1611, 1612, 1711, 1712, 1811, 2111, 2112, 2211,
        2221, 2231, 2311, 2312, 2313, 2321, 2331, 2411, 3111, 3121,
        7111, 7112, 7121, 8111, 8121, 8122, 9111, 9112, 9121, 9122,
        9123, 9124, 9125, 9211, 9311, 9321, 9331, 9341
    ],
    "LULC_FOREST"  : [
        5111, 5112, 5113, 5114, 5115, 5116, 5117, 5118, 5121, 5122, 5123
    ],
    **_COMMON
}

# COSc - Carta de Ocupacao do Solo Conjuntural (DGT), raster
COSC_RULES = {
    "LULC_EXCLUDE" : [100, 211, 212, 213, 500, 610, 620],
    "LULC_FOREST"  : [311, 312, 313, 321, 322, 323],
    **_COMMON
}

RULES = {"cos": COS_RULES, "cosc": COSC_RULES}


def get_rules(rules: str | dict = 'cos') -> dict:
    """
    Return a complete set of rules.

    Parameters
    ----------
    rules : str or dict, default 'cos'
        ``'cos'`` (COS 2018/2023), ``'cosc'`` (COSc), the path of a JSON file
        or a dictionary. Keys missing in the JSON/dictionary take the default
        values (only ``LULC_EXCLUDE`` and ``LULC_FOREST`` are mandatory).

    Returns
    -------
    dict
        Rules with every key described in this module.

    Raises
    ------
    ValueError
        Unknown rule set, or missing land-use classes.
    """

    if isinstance(rules, dict):
        user = rules
    elif rules in RULES:
        return copy.deepcopy(RULES[rules])
    elif isinstance(rules, str) and rules.lower().endswith('.json'):
        with open(rules, 'r', encoding='utf-8') as f:
            user = json.load(f)
    else:
        raise ValueError(
            f"Unknown rules '{rules}': use 'cos', 'cosc', a JSON file or a dict"
        )

    for k in ("LULC_EXCLUDE", "LULC_FOREST"):
        if not user.get(k):
            raise ValueError(f"Rules without {k}")

    res = copy.deepcopy(_COMMON)
    res.update(copy.deepcopy(user))

    return res
