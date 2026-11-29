"""
Read vector files into GeoDataFrames, dicts, coordinate lists or QGIS layers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import geopandas as gpd
    from qgis.core import QgsVectorLayer


import os
import unicodedata

from glass.prop.df import lst_layers

def normalizar_string(texto: object) -> str:
    """
    Normalise a string for comparison: remove accents, lower case and strip.

    Parameters
    ----------
    texto : object
        Text (other types are converted with ``str``).

    Returns
    -------
    str
        E.g. ``'Rede Viária '`` -> ``'rede viaria'``.
    """
    if not isinstance(texto, str):
        texto = str(texto)
    # Transforma "Rede Viária" em "rede viaria"
    nfkd_form = unicodedata.normalize('NFKD', texto)
    return "".join([c for c in nfkd_form if not unicodedata.combining(c)]).lower().strip()


def shp_to_obj(shp: str, geom_col: str | None = None, fields: str | list[str] | None = None,
    output: str = 'df', srs_to: int | None = None,
    colsAsArray: bool | None = None, geom_as_wkt: bool | None = None, lyr: str | None = None,
    outgeom: str | None = None, force2D: bool | None = None,
    organize_polygons: str | None = None) -> gpd.GeoDataFrame | dict | list[dict]:
    """
    Read a vector file (any OGR format) into a GeoDataFrame or dict.

    Parameters
    ----------
    shp : str
        Path to the file. For a File Geodatabase, either pass ``lyr`` or append
        the layer to the path (``.../data.gdb/roads``).
    geom_col : str, optional
        Name of the geometry column; detected (``geometry`` or ``geom``) if
        omitted.
    fields : str or list of str, optional
        Attribute columns to keep (the geometry is always kept).
    output : str, default 'df'
        ``'df'`` (GeoDataFrame), ``'dict'`` or ``'array'`` (list of records with
        a ``FID`` column). In dict outputs the geometry column is ``GEOM``.
    srs_to : int, optional
        EPSG code to reproject to.
    colsAsArray : bool, optional
        With ``output='dict'``, return ``{column: [values]}``.
    geom_as_wkt : bool, optional
        In dict outputs, convert geometries to WKT strings.
    lyr : str, optional
        Layer name in multi-layer sources. Matched ignoring accents and case.
    outgeom : str, optional
        New name for the geometry column.
    force2D : bool, optional
        If True, drop Z values.
    organize_polygons : str, optional
        Value of the GDAL option ``OGR_ORGANIZE_POLYGONS`` (``'SKIP'``,
        ``'ONLY_CCW'``) set before reading.

    Returns
    -------
    geopandas.GeoDataFrame, dict or list of dict
        Data in the format given by ``output``.
    """

    import geopandas as gp
    from glass.prop.prj import df_epsg

    if organize_polygons:
        os.environ['OGR_ORGANIZE_POLYGONS'] = organize_polygons

    if '.gdb' in shp and not lyr:
        lyr = os.path.basename(shp)
        shp = os.path.dirname(shp)

        if shp[-4:] != '.gdb':
            shp = os.path.dirname(shp)

    if not lyr:
        df = gp.read_file(shp, engine="pyogrio")
    else:
        lyrs = lst_layers(shp)

        lyr_alvo = None
        lyrnorm = normalizar_string(lyr)

        for lyr_real in lyrs:
            if normalizar_string(lyr_real) == lyrnorm:
                lyr_alvo = lyr_real
        
        if lyr_alvo is None:
            lyr_alvo = lyr

        df = gp.read_file(shp, layer=lyr_alvo, engine="pyogrio")

    # Get name of geometry col
    if not geom_col:
        for c in df.columns.values:
            if c == 'geometry' or c == 'geom':
                geom_col = c
                break
    
    if force2D:
        df[geom_col] = df[geom_col].force_2d()
    
    epsg = df_epsg(df, geom_col) if srs_to else None
    
    # Get Fields to Mantain
    if fields:
        from glass.pd.cols import del_cols_notin_ref

        df = del_cols_notin_ref(df, fields, geomCol=geom_col)
    
    # Project if necessary
    if srs_to != epsg and type(srs_to) == int:
        from glass.prj.obj import df_prj

        df = df_prj(df, srs_to)
    
    if outgeom:
        df.rename(columns={geom_col : outgeom}, inplace=True)
    
    # Produce output
    if output != 'df':

        df.rename(columns={geom_col: "GEOM"}, inplace=True)

        if geom_as_wkt:
            df["GEOM"] = df.GEOM.astype(str)

        if output == 'dict':
            orientation = "index" if not colsAsArray else "list"
        elif output == 'array':
            df["FID"] = df.index

            orientation = "records"
        
        else:
            orientation = 'dict'
        
        data = df.to_dict(orient=orientation)

        return data
    else:
        return df


def points_to_list(pntShp: str, listVal: str = 'tuple', inEpsg: int | None = None,
                   outEpsg: int | None = None) -> list[tuple[float, float]] | list[dict]:
    """
    Read a point file into a list of coordinates.

    Parameters
    ----------
    pntShp : str
        Point vector file.
    listVal : str, default 'tuple'
        ``'tuple'`` -> ``[(x, y), ...]``; ``'dict'`` ->
        ``[{'id': fid, 'x': x, 'y': y}, ...]``.
    inEpsg : int, optional
        EPSG code of the input (used with ``outEpsg``).
    outEpsg : int, optional
        EPSG code to reproject to.

    Returns
    -------
    list
        Coordinates in the format given by ``listVal``.

    Raises
    ------
    ValueError
        If ``listVal`` is not ``'tuple'`` or ``'dict'``.
    """
    
    geoDf = shp_to_obj(pntShp)
    
    if inEpsg and outEpsg and inEpsg != outEpsg:
        from glass.prj.obj import df_prj
        
        geoDf = df_prj(geoDf, outEpsg)
    
    geoDf["x"] = geoDf.geometry.x.astype(float)
    geoDf["y"] = geoDf.geometry.y.astype(float)
    
    if listVal == 'tuple':
        subset = geoDf[['x', 'y']]
    
        coords = [tuple(x) for x in subset.values]
    
    elif listVal == 'dict':
        geoDf["id"] = geoDf.index
        subset = geoDf[['id', 'x', 'y']]
        
        coords = subset.to_dict(orient='records')
    
    else:
        raise ValueError(
            'Value of listVal is not Valid. Please use "tuple" or "dict"'
        )
    
    return coords



def shp_to_qgslyr(shp: str, name: str | None = None) -> QgsVectorLayer:
    """
    Open a vector file as a QGIS vector layer.

    Parameters
    ----------
    shp : str
        Path to the file.
    name : str, optional
        Layer name; defaults to the file name.

    Returns
    -------
    qgis.core.QgsVectorLayer
        Layer created with the ``ogr`` provider.
    """

    from qgis.core import QgsVectorLayer

    from glass.pys.oss import fprop

    lyr = QgsVectorLayer(shp, name if name else fprop(shp, 'fn'), 'ogr')

    return lyr

