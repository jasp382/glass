"""
Tools applying statistic methods using ArcGIS and ArcPy
"""

from __future__ import annotations


def raster_pearson_correlation(x: str, y: str) -> float:
    """
    Pearson correlation between the cells of two rasters (same grid).

    Parameters
    ----------
    x : str
        First raster.
    y : str
        Second raster.

    Returns
    -------
    float
        Coefficient.
    """
    
    import numpy
    from glass.esri.rd.rst import rst_to_array
    
    vx = rst_to_array(x, flatten=True, with_nodata=False)
    vy = rst_to_array(y, flatten=True, with_nodata=False)
    
    cof = numpy.corrcoef(vx, vy)[0, 1]
    
    return cof


def pearson_correlation_matrix_from_dbase(dbf: str, fields: list[str], outFile: str) -> None:
    """
    Pearson correlation matrix between fields of a table, written to a file.

    Parameters
    ----------
    dbf : str
        Table.
    fields : list of str
        Fields.
    outFile : str
        Output file.

    Raises
    ------
    ValueError
        If ``fields`` is not a list.
    """
    
    import arcpy
    import numpy
    import os
    import xlwt
    
    if type(fields) != list:
        raise ValueError("fields must be a list")
    
    cursor = arcpy.SearchCursor(dbf)
    
    linha = cursor.next()
    
    corrMatrix = {}
    while linha:
        for field in fields:
            v = linha.getValue(field)
            
            if field not in corrMatrix:
                corrMatrix[field] = [v]
            
            else:
                corrMatrix[field].append(v)
        
        linha = cursor.next()
    
    xls = xlwt.Workbook()
    sht = xls.add_sheet(os.path.splitext(os.path.basename(dbf))[0])
    
    # Write columns and rows titles
    for i in range(len(fields)):
        # COLUMNS
        sht.write(0, i+1, fields[i])
        # ROWS
        sht.write(i+1, 0, fields[i])
    
    # Write coeficients
    for i in range(len(fields)):
        for e in range(len(fields)):
            sht.write(i+1, e+1, numpy.corrcoef(
                numpy.array(corrMatrix[fields[i]]),
                numpy.array(corrMatrix[fields[e]])
            )[0, 1])
    
    # Save result
    xls.save(outFile)

