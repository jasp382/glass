"""
Publish PostGIS databases in GeoServer with generated or given styles.
"""

from __future__ import annotations


def _check(res: dict) -> dict:
    """
    Stop with an error when a GeoServer request failed.

    Parameters
    ----------
    res : dict
        Result of a ``glass.wg.gsrv`` function.

    Returns
    -------
    dict
        ``res``, when ``res["status"]`` is 1.

    Raises
    ------
    RuntimeError
        With the HTTP status and GeoServer message otherwise.
    """

    if res["status"] != 1:
        raise RuntimeError(f'GeoServer request failed ({res["http"]}): {res["data"]}')

    return res


def pgtables_to_layer_withStyle_by_col(
    pgtables: str | list[str], sldData: str, db: str, workName: str | None = None,
    storeName: str | None = None, sldGeom: str = 'Polygon',
    DATATYPE: str = 'QUANTITATIVE', TABLE_DESIGNATION: str | None = None,
    COL_DESIGNATION: str | None = None, exclude_cols: str | list[str] | None = None,
    pathToSLDfiles: str | None = None) -> str:
    """
    Publish PostGIS tables as GeoServer layers with one style per column.

    Creates (replaces) a workspace and a PostGIS store, publishes each table
    and, for each column, writes an SLD with the classes given in
    ``sldData``, creates the style and adds it to the layer. The style of
    the first column becomes the default style.

    Parameters
    ----------
    pgtables : str or list of str
        Tables to publish.
    sldData : str
        Excel file with the style specification.

        QUANTITATIVE: two sheets. Sheet 0 (colours), indexed by class id::

            cls_id | R | G | B | STROKE_R | STROKE_G | STROKE_B | STROKE_W | OPACITY
               1   | X | X | X |    X     |    X     |    X     |    1     |   1

        Sheet 1 (class breaks), one row per column, ``n + 1`` breaks for
        ``n`` classes::

                  | 0 | 1 |  2 |  3
            col_0 | 0 | 5 | 10 | 15

        CATEGORICAL: one sheet indexed by category value with the same
        colour columns.
    db : str
        PostgreSQL database.
    workName : str, optional
        Workspace to create (``w_<db>`` if omitted).
    storeName : str, optional
        Store to create (``db`` if omitted).
    sldGeom : str, default 'Polygon'
        Geometry type of the symbolizers: ``'Polygon'`` or ``'Line'``.
    DATATYPE : str, default 'QUANTITATIVE'
        ``'QUANTITATIVE'`` or ``'CATEGORICAL'``.
    TABLE_DESIGNATION : str, optional
        Excel file mapping each table (index) to the layer title.
    COL_DESIGNATION : str, optional
        Excel file mapping each column (index) to the name used for its
        style (``<table>_<name>``; no spaces).
    exclude_cols : str or list of str, optional
        Columns without a style.
    pathToSLDfiles : str, optional
        Folder for the SLD files (``sldFiles`` next to ``sldData`` if
        omitted).

    Returns
    -------
    str
        Workspace name.

    Raises
    ------
    ValueError
        If the inputs are not valid.
    RuntimeError
        If a GeoServer request fails.
    
    """
    
    import os
    from glass.pys          import obj_to_lst
    from glass.rd           import tbl_to_obj
    from glass.pys.oss      import mkdir
    from glass.prop.sql     import cols_name
    from glass.wg.gsrv.ws   import create_ws
    from glass.wg.gsrv.st   import add_pgstore
    from glass.wg.gsrv.lyr  import add_pglyr
    from glass.wg.gsrv.sty  import create_style, assign_style_to_layer
    from glass.wg.sld       import write_sld
    
    # Sanitize PGtables
    pgtables = obj_to_lst(pgtables)
    
    if not pgtables:
        raise ValueError('pgtables value is not valid!')
    
    exclude_cols = obj_to_lst(exclude_cols)
    
    STY_DESIGNATION = tbl_to_obj(
        COL_DESIGNATION, useFirstColAsIndex=True, output='dict', 
        colsAsArray=True
    ) if COL_DESIGNATION else None
    
    LYR_DESIGNATION = tbl_to_obj(
        TABLE_DESIGNATION, useFirstColAsIndex=True, output='dict',
        colsAsArray=True
    ) if TABLE_DESIGNATION else None
    
    # Get intervals and colors data
    if DATATYPE == 'QUANTITATIVE':
        if os.path.exists(sldData):
            FF = os.path.splitext(sldData)[1]
            if FF == '.xls' or FF == '.xlsx':
                colorsDict    = tbl_to_obj(
                    sldData, sheet=0, useFirstColAsIndex=True, output='dict'
                ); intervalsDict = tbl_to_obj(
                    sldData, sheet=1, useFirstColAsIndex=True, output='dict'
                )
            
            else:
                raise ValueError((
                    'At the moment, for DATATYPE QUANTITATIVE, sldData '
                    'has to be a xls table'
                ))
        
        else:
            raise ValueError((
                '{} is not a valid file'
            ).format(sldData))
    
    elif DATATYPE == 'CATEGORICAL':
        if os.path.exists(sldData):
            if os.path.splitext(sldData)[1] in ('.xls', '.xlsx'):
                colorsDict = tbl_to_obj(
                    sldData, sheet=0, useFirstColAsIndex=True, output='dict'
                )
            
            else:
                raise ValueError((
                    'At the moment, for DATATYPE CATEGORICAL, sldData '
                    'has to be a xls table'
                ))
        else:
            raise ValueError((
                '{} is not a valid file'
            ).format(sldData))
    
    else:
        raise ValueError('{} is not avaiable at the moment'.format(DATATYPE))
    
    # Create Workspace
    workName = 'w_{}'.format(db) if not workName else workName
    
    _check(create_ws(workName, overwrite=True))
    
    # Create Store
    storeName = db if not storeName else storeName
    _check(add_pgstore(db, workName, storeName))
    
    # Create folder for sld's
    wTmp = mkdir(os.path.join(
        os.path.dirname(sldData), 'sldFiles'
    )) if not pathToSLDfiles else pathToSLDfiles
    
    # For each table in PGTABLES
    for PGTABLE in pgtables:
        # Publish Postgis table
        TITLE = None if not LYR_DESIGNATION else LYR_DESIGNATION[PGTABLE][0]
        _check(add_pglyr(PGTABLE, workName, storeName, title=TITLE))
        
        first_style = True
        
        # List PGTABLE columns
        pgCols = cols_name(db, PGTABLE)
        
        # For each column
        for col in pgCols:
            if exclude_cols and col in exclude_cols:
                continue
            
            STYLE_NAME = '{}_{}'.format(
                PGTABLE, STY_DESIGNATION[col][0]
            ) if STY_DESIGNATION else '{}_{}'.format(PGTABLE, col)
            
            # Create Object with association between colors and intervals
            d = {}
            OPACITY = str(colorsDict[1]['OPACITY'])
            for i in colorsDict:
                d[i] = {
                    'R'   : colorsDict[i]['R'],
                    'G'   : colorsDict[i]['G'],
                    'B'   : colorsDict[i]['B']
                }
                
                if DATATYPE == 'QUANTITATIVE':
                    d[i]['min'] = intervalsDict[col][i-1]
                    d[i]['max'] = intervalsDict[col][i]
                
                if 'STROKE_R' in colorsDict[i] and \
                   'STROKE_G' in colorsDict[i] and \
                   'STROKE_B' in colorsDict[i]:
                    d[i]['STROKE'] = {
                        'R' : colorsDict[i]['STROKE_R'],
                        'G' : colorsDict[i]['STROKE_G'],
                        'B' : colorsDict[i]['STROKE_B']
                    }
                    
                    if 'STROKE_W' in colorsDict[i]:
                        d[i]['STROKE']['WIDTH'] = colorsDict[i]['STROKE_W']
            
            # Create SLD
            sldFile = write_sld(
                col, d,
                os.path.join(wTmp, '{}.sld'.format(col)),
                geometry=sldGeom, DATA=DATATYPE,
                opacity=OPACITY
            )
            
            # Create Style (replacing an existing one with the same name)
            _check(create_style(STYLE_NAME, sldFile, overwrite=True))
            
            # Apply SLD: the first column gives the default style
            _check(assign_style_to_layer(
                STYLE_NAME, PGTABLE, ws=workName, default=first_style
            ))
            first_style = False
    
    return workName


def pgtables_groups_to_layers(groups_of_tables: dict[str, str], db: str,
                              workName: str | None, storeName: str | None) -> str:
    """
    Publish groups of PostGIS tables, one style per group.

    A group is the set of tables whose name contains a basename; all its
    tables get the same default style, created from an SLD file.

    Parameters
    ----------
    groups_of_tables : dict of {str: str}
        ``{basename: sld_file}``.
    db : str
        PostgreSQL database.
    workName : str or None
        Workspace to create (``w_<db>`` if None).
    storeName : str or None
        Store to create (``db`` if None).

    Returns
    -------
    str
        Workspace name.

    Raises
    ------
    RuntimeError
        If a GeoServer request fails.
    
    """
    
    import os
    from glass.prop.sql     import lst_tbl
    from glass.wg.gsrv.ws   import create_ws
    from glass.wg.gsrv.st   import add_pgstore
    from glass.wg.gsrv.lyr  import add_pglyr
    from glass.wg.gsrv.sty  import create_style, assign_style_to_layer
    
    # Create a new workspace
    workName = 'w_{}'.format(db) if not workName else workName
    
    _check(create_ws(workName, overwrite=True))
    
    # Create a new store
    storeName = db if not storeName else storeName
    _check(add_pgstore(db, workName, storeName))
    
    # For each group:
    for group in groups_of_tables:
        print("START PROCESSING {} GROUP".format(group))
        
        # - Identify tables
        tables = lst_tbl(db, basename=group, excludeViews=True)
        
        # - Create Style
        STYLE_NAME = os.path.splitext(os.path.basename(groups_of_tables[group]))[0]
        
        _check(create_style(STYLE_NAME, groups_of_tables[group], overwrite=True))
        
        # - Create layers
        # - Assign style
        for table in tables:
            TITLE = 'lyr_{}'.format(table)
            _check(add_pglyr(table, workName, storeName, title=TITLE))
            
            _check(assign_style_to_layer(
                STYLE_NAME, table, ws=workName, default=True
            ))
        
        print("{} GROUP IS IN GEOSERVER".format(group))
    
    return workName

