"""
Raster statistics by feature 
"""

from __future__ import annotations

def statistics_by_line_feat(lines: str, raster: str, statistic: str, new_field: str) -> None:
    """
    Write a raster statistic of the vertices of each line into a new field of
    the line file. Only cells under vertices are used, so results depend on the
    vertex density.

    Parameters
    ----------
    lines : str
        Line vector file (updated in place).
    raster : str
        Raster.
    statistic : str
        ``'minimum'``, ``'maximum'``, ``'mean'`` or ``'sum'``.
    new_field : str
        Name of the new real field.
    """
    
    from osgeo         import ogr, gdal
    from glass.prop.df import drv_name
    from glass.smp     import pnt_val_on_rst
    
    # Open feature class
    shp = ogr.GetDriverByName(
        drv_name(lines)).Open(lines, 1)
    lyr = shp.GetLayer()
    # Create new field
    lyr.CreateField(ogr.FieldDefn(new_field, ogr.OFTReal))
    
    # Open Raster
    img = gdal.Open(raster)
    geo_transform = img.GetGeoTransform()
    band = img.GetRasterBand(1)
    
    # For feature in layer
    for feat in lyr:
        rst_values = []
        # For point in line
        lnh = feat.GetGeometryRef()
        num_pnt = lnh.GetPointCount()
        for pnt in range(num_pnt):
            x, y, z = lnh.GetPoint(pnt)
            cell = pnt_val_on_rst(x, y, band, geo_transform)
            if not cell:
                continue
            else:
                rst_values.append(cell)
        
        if len(rst_values):
            if statistic == 'minimum':
                value = min(rst_values)
            elif statistic == 'maximum':
                value = max(rst_values)
            elif statistic == 'mean':
                value = sum(rst_values) / len(rst_values)
            elif statistic == 'sum':
                value = sum(rst_values)
        
        else:
            continue
        
        feat.SetField(new_field, value)
        lyr.SetFeature(feat)

