"""
Record Geometric Properties in some Table
"""

from __future__ import annotations

import arcpy


def geom_attr_to_shp(lyr: str, field_name: str, geom_attr: str = "AREA", srs: str = "",
                     area_unit: str = "SQUARE_METERS", lenunit: str | None = None) -> str:
    """
    Write a geometric property of each feature to a field
    (``CalculateGeometryAttributes``).

    Parameters
    ----------
    lyr : str
        Layer or feature class.
    field_name : str
        Field.
    geom_attr : str, default "AREA"
        Property (``AREA``, ``LENGTH``, ``PERIMETER_LENGTH``,
        ``CENTROID_X``...).
    srs : str, default ""
        Coordinate system used for the calculation.
    area_unit : str, default "SQUARE_METERS"
        Area unit.
    lenunit : str, optional
        Length unit.

    Returns
    -------
    str
        Updated layer.
    """

    area_unit = None if lenunit else area_unit

    nlyr = arcpy.management.CalculateGeometryAttributes(
        lyr,
        geometry_property=[[field_name, geom_attr]],
        area_unit=area_unit,
        length_unit=lenunit,
        coordinate_system=srs
    )[0]
    
    return nlyr

