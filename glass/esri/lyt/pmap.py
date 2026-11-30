"""
Automatic Layouts production
"""

from __future__ import annotations

def layoutv1(mxd: str, geodata: str, mapstbl: str, lyt_template: str, map_template: str, lyrint: str, outmaps: str) -> str:
    """
    Export one map per row of a table from an ArcGIS Pro project template,
    swapping the data source of a classed layer.

    Parameters
    ----------
    mxd : str
        ArcGIS Pro project (``.aprx``).
    geodata : str
        Folder with the data of each map (``<slug>.shp``).
    mapstbl : str
        Table with one row per map (``slug``, title...).
    lyt_template : str
        Layout name.
    map_template : str
        Map name.
    lyrint : str
        Layer whose data source changes.
    outmaps : str
        Output folder (JPG and copy of the project).

    Returns
    -------
    str
        ``outmaps``.
    """

    import arcpy
    import os
    from glass.rd import tbl_to_obj

    mapstodo = tbl_to_obj(mapstbl)

    mapsattr = list(mapstodo.columns.values)

    aprx = arcpy.mp.ArcGISProject(mxd)

    # Get map
    mapobj = aprx.listMaps(map_template)[0]
    lyr = mapobj.listLayers(lyrint)[0]

    mapstodo = mapstodo.fillna('')

    for i, r in mapstodo.iterrows():
        current_dict = lyr.connectionProperties

        replace_dict = {
            'connection_info' : {'database' : geodata},
            'dataset' : f'{r.slug}.shp',
            'workspace_factory' : 'Shape File'
        }

        lyr.updateConnectionProperties(current_dict, replace_dict)

        # Get Layout
        lyt = aprx.listLayouts(lyt_template)[0]

        # List elements
        elm = lyt.listElements("TEXT_ELEMENT")

        # Replace elements
        for e in elm:
            if e.name in mapsattr:
                #if not r[e.name]: continue

                #if math.isnan(r[e.name]): continue
                if str(r[e.name]) == 'nan': continue

                if type(r[e.name]) == float:
                    e.text = str(r[e.name]).replace('.', ',')

                else:
                    e.text = str(r[e.name])
        
        lyt.exportToJPEG(os.path.join(
            outmaps, f'{r.slug}.jpg'), resolution=500)
        
        aprx.saveACopy(os.path.join(outmaps, f'{r.slug}.aprx'))
    
    return outmaps


def layoutv1_nmaps(nmaps: int, mxd: str, geodata: str, mapstbl: str, lyttmp: str, mapst: list[str], lyrints: list[str], outmaps: str) -> str:
    """
    Like :func:`layoutv1` for layouts with several map frames.

    Parameters
    ----------
    nmaps : int
        Number of map frames.
    mxd : str
        ArcGIS Pro project.
    geodata : str
        Data folder.
    mapstbl : str
        Table with one row per layout.
    lyttmp : str
        Layout name.
    mapst : list of str
        Map names.
    lyrints : list of str
        Layer of each map.
    outmaps : str
        Output folder.

    Returns
    -------
    str
        ``outmaps``.
    """

    import arcpy
    import os
    from glass.rd import tbl_to_obj

    mapstodo = tbl_to_obj(mapstbl)

    return outmaps

