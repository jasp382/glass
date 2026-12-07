"""
Afforestation / reforestation potential.

Pre-analysis of the areas that can be planted, for carbon-market projects:
removes the areas where a plantation is not possible (roads, artificial and
agricultural land, water, rock, fuel-break strips, existing investment
projects, forest) and classifies the remaining areas by slope.

Developed in collaboration with Sylvestris Atlantica (2023-2024).
See ``docs/workflows/afforestation_preanalysis.md``.

Modules
-------
rules
    Land-use classes and fuel-break categories used by the procedure.
preanls
    The pre-analysis workflow (PostGIS + GRASS GIS).
"""
