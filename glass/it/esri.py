"""
arcgis2geojson is a derivative work of ESRI's arcgis-to-geojson-utils:
https://github.com/Esri/arcgis-to-geojson-utils/
Original code is Copyright 2015 by Esri and was licensed under
the Apache License, Version 2.0: http://www.apache.org/licenses/LICENSE-2.0
Ported to Python in 2016 by Chris Shaw.

arcgis2geojson is made available under the MIT License.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any


import json
import logging
import numbers


def pointsEqual(a: list[float], b: list[float]) -> bool:
    """
    Check whether two points ``[x, y(, z)]`` are equal.

    Parameters
    ----------
    a, b : list of float
        Points.

    Returns
    -------
    bool
        True if all coordinates are equal.
    """
    for i in range(0, len(a)):
        if a[i] != b[i]:
            return False
    return True


def closeRing(coordinates: list[list[float]]) -> list[list[float]]:
    """
    Close a ring by appending its first point when it differs from the last.

    Parameters
    ----------
    coordinates : list of list of float
        Ring coordinates (changed in place).

    Returns
    -------
    list of list of float
        The closed ring.
    """
    if not pointsEqual(coordinates[0], coordinates[len(coordinates) - 1]):
        coordinates.append(coordinates[0])
    return coordinates


def ringIsClockwise(ringToTest: list[list[float]]) -> bool:
    """
    Check whether a ring is clockwise (an outer ring in ArcGIS JSON;
    counter-clockwise rings are holes).

    Parameters
    ----------
    ringToTest : list of list of float
        Ring coordinates.

    Returns
    -------
    bool
        True if clockwise.
    """

    total = 0
    i = 0
    rLength = len(ringToTest)
    pt1 = ringToTest[i]
    pt2 = None
    for i in range(0, rLength - 1):
        pt2 = ringToTest[i + 1]
        total += (pt2[0] - pt1[0]) * (pt2[1] + pt1[1])
        pt1 = pt2

    return (total >= 0)


def vertexIntersectsVertex(a1: list[float], a2: list[float],
                           b1: list[float], b2: list[float]) -> bool:
    """
    Check whether segment ``a1-a2`` intersects segment ``b1-b2``.

    Parameters
    ----------
    a1, a2 : list of float
        End points of the first segment.
    b1, b2 : list of float
        End points of the second segment.

    Returns
    -------
    bool
        True if the segments intersect (parallel segments return False).
    """
    uaT = (b2[0] - b1[0]) * (a1[1] - b1[1]) - (b2[1] - b1[1]) * (a1[0] - b1[0])
    ubT = (a2[0] - a1[0]) * (a1[1] - b1[1]) - (a2[1] - a1[1]) * (a1[0] - b1[0])
    uB = (b2[1] - b1[1]) * (a2[0] - a1[0]) - (b2[0] - b1[0]) * (a2[1] - a1[1])

    if uB != 0:
        ua = uaT / uB
        ub = ubT / uB

        if ua >= 0 and ua <= 1 and ub >= 0 and ub <= 1:
            return True

    return False


def arrayIntersectsArray(a: list[list[float]], b: list[list[float]]) -> bool:
    """
    Check whether any segment of line ``a`` intersects any segment of line ``b``.

    Parameters
    ----------
    a, b : list of list of float
        Line or ring coordinates.

    Returns
    -------
    bool
        True if they intersect.
    """
    for i in range(0, len(a)-1):
        for j in range(0, len(b)-1):
            if vertexIntersectsVertex(a[i], a[i + 1], b[j], b[j + 1]):
                return True

    return False


def coordinatesContainPoint(coordinates: list[list[float]], point: list[float]) -> bool:
    """
    Point-in-polygon test (ray casting).

    Parameters
    ----------
    coordinates : list of list of float
        Ring coordinates.
    point : list of float
        Point ``[x, y]``.

    Returns
    -------
    bool
        True if the point is inside the ring.
    """

    contains = False
    l = len(coordinates)
    i = -1
    j = l - 1
    while ((i + 1) < l):
        i = i + 1
        ci = coordinates[i]
        cj = coordinates[j]
        if ((ci[1] <= point[1] and point[1] < cj[1]) or (cj[1] <= point[1] and point[1] < ci[1])) and\
           (point[0] < (cj[0] - ci[0]) * (point[1] - ci[1]) / (cj[1] - ci[1]) + ci[0]):
            contains = not contains
        j = i
    return contains


def coordinatesContainCoordinates(outer: list[list[float]], inner: list[list[float]]) -> bool:
    """
    Check whether ring ``inner`` lies inside ring ``outer`` (no intersection
    and first point inside).

    Parameters
    ----------
    outer : list of list of float
        Outer ring.
    inner : list of list of float
        Candidate inner ring.

    Returns
    -------
    bool
        True if ``inner`` is inside ``outer``.
    """
    intersects = arrayIntersectsArray(outer, inner)
    contains = coordinatesContainPoint(outer, inner[0])
    if not intersects and contains:
        return True
    return False


def convertRingsToGeoJSON(rings: list[list[list[float]]]) -> dict[str, Any]:
    """
    Convert ArcGIS JSON polygon rings into a GeoJSON Polygon or MultiPolygon.

    Clockwise rings are outer rings and counter-clockwise rings are holes;
    each hole is assigned to the outer ring that contains (or intersects) it.
    Rings are rewound to follow RFC 7946.

    Parameters
    ----------
    rings : list
        ArcGIS ``rings`` array.

    Returns
    -------
    dict
        GeoJSON geometry (``{'type': 'Polygon'|'MultiPolygon',
        'coordinates': ...}``).
    """

    outerRings = []
    holes = []
    x = None  # iterator
    outerRing = None  # current outer ring being evaluated
    hole = None  # current hole being evaluated

    # for each ring
    for r in range(0, len(rings)):
        ring = closeRing(rings[r])
        if len(ring) < 4:
            continue

        # is this ring an outer ring? is it clockwise?
        if ringIsClockwise(ring):
            polygon = [ring[::-1]]
            outerRings.append(polygon)  # wind outer rings counterclockwise for RFC 7946 compliance
        else:
            holes.append(ring[::-1])  # wind inner rings clockwise for RFC 7946 compliance

    uncontainedHoles = []

    # while there are holes left...
    while len(holes):
        # pop a hole off out stack
        hole = holes.pop()

        # loop over all outer rings and see if they contain our hole.
        contained = False
        x = len(outerRings) - 1
        while (x >= 0):
            outerRing = outerRings[x][0]
            if coordinatesContainCoordinates(outerRing, hole):
                # the hole is contained push it into our polygon
                outerRings[x].append(hole)
                contained = True
                break
            x = x-1

        # ring is not contained in any outer ring
        # sometimes this happens https://github.com/Esri/esri-leaflet/issues/320
        if not contained:
            uncontainedHoles.append(hole)

    # if we couldn't match any holes using contains we can try intersects...
    while len(uncontainedHoles):
        # pop a hole off out stack
        hole = uncontainedHoles.pop()

        # loop over all outer rings and see if any intersect our hole.
        intersects = False
        x = len(outerRings) - 1
        while (x >= 0):
            outerRing = outerRings[x][0]
            if arrayIntersectsArray(outerRing, hole):
                # the hole is contained push it into our polygon
                outerRings[x].append(hole)
                intersects = True
                break
            x = x-1

        if not intersects:
            outerRings.append([hole[::-1]])

    if len(outerRings) == 1:
        return {
            'type': 'Polygon',
            'coordinates': outerRings[0]
        }
    else:
        return {
            'type': 'MultiPolygon',
            'coordinates': outerRings
        }


def getId(attributes: dict[str, Any], idAttribute: str | None = None) -> int | float | str:
    """
    Return the feature id from the attributes of an ArcGIS feature.

    Parameters
    ----------
    attributes : dict
        Feature attributes.
    idAttribute : str, optional
        Attribute to try first; then ``OBJECTID`` and ``FID``.

    Returns
    -------
    int, float or str
        Id value.

    Raises
    ------
    KeyError
        If none of the attributes exists with a number or string value.
    """
    keys = [idAttribute, 'OBJECTID', 'FID'] if idAttribute else ['OBJECTID', 'FID']
    for key in keys:
        if key in attributes and (
                isinstance(attributes[key], numbers.Number) or
                isinstance(attributes[key], str)):
            return attributes[key]
    raise KeyError('No valid id attribute found')


def arcgis2geojson(arcgis: str | dict[str, Any], idAttribute: str | None = None) -> str | dict[str, Any]:
    """
    Convert ArcGIS JSON to GeoJSON, keeping the input type.

    Parameters
    ----------
    arcgis : str or dict
        ArcGIS JSON as text or decoded object.
    idAttribute : str, optional
        Attribute used as the feature id.

    Returns
    -------
    str or dict
        GeoJSON as text (if ``arcgis`` is a str) or dict.
    """
    if isinstance(arcgis, str):
        return json.dumps(json_to_gjson(json.loads(arcgis), idAttribute))
    else:
        return json_to_gjson(arcgis, idAttribute)


def json_to_gjson(arcgis: dict[str, Any], idAttribute: str | None = None) -> dict[str, Any]:
    """
    Convert an ArcGIS JSON object (feature set, feature, geometry or envelope)
    to a GeoJSON object.

    A warning is logged when the spatial reference is not EPSG:4326 (GeoJSON
    assumes WGS 84).

    Parameters
    ----------
    arcgis : dict
        ArcGIS JSON object.
    idAttribute : str, optional
        Attribute used as the feature id (``OBJECTID``/``FID`` otherwise).

    Returns
    -------
    dict
        GeoJSON object.
    """

    geojson = {}

    if 'features' in arcgis and arcgis['features']:
        geojson['type'] = 'FeatureCollection'
        geojson['features'] = []
        for feature in arcgis['features']:
            geojson['features'].append(json_to_gjson(feature, idAttribute))

    if 'x' in arcgis and isinstance(arcgis['x'], numbers.Number) and\
            'y' in arcgis and isinstance(arcgis['y'], numbers.Number):
        geojson['type'] = 'Point'
        geojson['coordinates'] = [arcgis['x'], arcgis['y']]
        if 'z' in arcgis and isinstance(arcgis['z'], numbers.Number):
            geojson['coordinates'].append(arcgis['z'])

    if 'points' in arcgis:
        geojson['type'] = 'MultiPoint'
        geojson['coordinates'] = arcgis['points']

    if 'paths' in arcgis:
        if len(arcgis['paths']) == 1:
            geojson['type'] = 'LineString'
            geojson['coordinates'] = arcgis['paths'][0]
        else:
            geojson['type'] = 'MultiLineString'
            geojson['coordinates'] = arcgis['paths']

    if 'rings' in arcgis:
        geojson = convertRingsToGeoJSON(arcgis['rings'])

    if 'xmin' in arcgis and isinstance(arcgis['xmin'], numbers.Number) and\
            'ymin' in arcgis and isinstance(arcgis['ymin'], numbers.Number) and\
            'xmax' in arcgis and isinstance(arcgis['xmax'], numbers.Number) and\
            'ymax' in arcgis and isinstance(arcgis['ymax'], numbers.Number):
        geojson['type'] = 'Polygon'
        geojson['coordinates'] = [[
            [arcgis['xmax'], arcgis['ymax']],
            [arcgis['xmin'], arcgis['ymax']],
            [arcgis['xmin'], arcgis['ymin']],
            [arcgis['xmax'], arcgis['ymin']],
            [arcgis['xmax'], arcgis['ymax']]
        ]]

    if 'geometry' in arcgis or 'attributes' in arcgis:
        geojson['type'] = 'Feature'
        if 'geometry' in arcgis:
            geojson['geometry'] = json_to_gjson(arcgis['geometry'])
        else:
            geojson['geometry'] = None

        if 'attributes' in arcgis:
            geojson['properties'] = arcgis['attributes']
            try:
                geojson['id'] = getId(arcgis['attributes'], idAttribute)
            except KeyError:
                # don't set an id
                pass
        else:
            geojson['properties'] = None

    if 'geometry' in geojson and not(geojson['geometry']):
        geojson['geometry'] = None

    if 'spatialReference' in arcgis and\
            'wkid' in arcgis['spatialReference'] and\
            arcgis['spatialReference']['wkid'] != 4326:
        logging.warning(
            'Object converted in non-standard crs - ' +\
            str(arcgis['spatialReference'])
        )

    return geojson
