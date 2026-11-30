"""
Tools for sampling
"""

from __future__ import annotations

import os
import numpy as np

from osgeo import gdal

from glass.prop.img import rst_epsg
from glass.wt.rst   import obj_to_rst
from glass.rd.shp   import shp_to_obj
from glass.wt.shp   import obj_to_shp
from glass.prop.prj import shp_epsg


"""
Get values for sample from raster
"""

def pnt_val_on_rst(pntX: float, pntY: float, raster: str | gdal.Dataset | np.ndarray,
                   geotransform: tuple | None = None, rstShape: tuple[int, int] | None = None) -> int | float:
    """
    Value of the raster cell at a location.

    Parameters
    ----------
    pntX : float
        X.
    pntY : float
        Y.
    raster : str, osgeo.gdal.Dataset or numpy.ndarray
        Raster file, dataset or array (array needs ``geotransform`` and
        ``rstShape``).
    geotransform : tuple, optional
        GDAL geotransform (with an array).
    rstShape : tuple of int, optional
        (rows, cols) (with an array).

    Returns
    -------
    int or float
        Cell value, or 0 outside the raster.

    Raises
    ------
    ValueError
        If ``raster`` is an invalid path or the array lacks geotransform/shape.
    """
    
    if type(raster) == str:
        if os.path.isfile(raster):
            img = gdal.Open(raster)
            geo_transform = img.GetGeoTransform()
            band = img.GetRasterBand(1)
        
            if not rstShape:
                tmpArray = np.array(band.ReadAsArray())
                nrLnh, nrCols = tmpArray.shape
        
            else:
                nrLnh, nrCols = rstShape
        
        else:
            raise ValueError('Raster is a string but not a file')
    
    else:
        geo_transform = geotransform if geotransform else None
        if not geo_transform:
            raise ValueError(
                'If raster is not a file, geotransform must be specified')
        
        if not rstShape:
            tmpArray = np.array(raster.ReadAsArray())
            nrLnh, nrCols = tmpArray.shape
        
        else:
            nrLnh, nrCols = rstShape
        
        band = raster
    
    px = int((pntX - geo_transform[0]) / geo_transform[1])
    py = int((pntY - geo_transform[3]) / geo_transform[5])
    
    if px < 0 or px > nrCols:
        return 0
    
    if py < 0 or py > nrLnh:
        return 0
    
    cell_value = band.ReadAsArray(px, py, 1, 1)
    
    cell_value = float(cell_value) if cell_value else None
    
    return cell_value


def gdal_valuesList_to_pointsList(raster: str, points_xy: list[tuple[float, float]]) -> list:
    """
    Raster values at a list of coordinates.

    Parameters
    ----------
    raster : str
        Raster file.
    points_xy : list of tuple
        (x, y) coordinates.

    Returns
    -------
    list
        Values (in order).
    """
    
    img = gdal.Open(raster)
    
    geo_transform = img.GetGeoTransform()
    band = img.GetRasterBand(1)
    
    array = np.array(band.ReadAsArray())
    lnh, col = array.shape
    
    values = []
    for pnt in points_xy:
        px = int((pnt[0] - geo_transform[0]) / geo_transform[1])
        
        if px < 0 or px > col:
            values.append(-9999)
            continue
        
        py = int((pnt[1] - geo_transform[3]) / geo_transform[5])
        if py < 0 or py > lnh:
            values.append(-9999)
            continue
        
        val = band.ReadAsArray(px, py, 1, 1)
        
        values.append(float(val))
    
    return values


def rst_val_to_points(pnt: str, rst: str) -> dict[int, object]:
    """
    Raster value at each point of a point file.

    Parameters
    ----------
    pnt : str
        Point file.
    rst : str
        Raster file.

    Returns
    -------
    dict
        FID -> value.
    """
    
    from osgeo         import ogr
    from glass.prop.df import drv_name
    
    values_by_point = {}
    shp = ogr.GetDriverByName(drv_name(pnt)).Open(pnt, 0)
    lyr = shp.GetLayer()
    
    img = gdal.Open(rst)
    geo_transform = img.GetGeoTransform()
    band = img.GetRasterBand(1)
    
    for feat in lyr:
        geom = feat.GetGeometryRef()
        mx, my = geom.GetX(), geom.GetY()
        px = int((mx - geo_transform[0]) / geo_transform[1])
        py = int((my - geo_transform[3]) / geo_transform[5])
        
        val_pix = band.ReadAsArray(px, py, 1, 1)
        
        values_by_point[int(feat.GetFID())] = float(val_pix[0][0])
    
    return values_by_point


def rst_val_to_points2(pnt: str, listRasters: list[str]) -> dict[int, list]:
    """
    Values of several rasters at each point of a point file.

    Parameters
    ----------
    pnt : str
        Point file.
    listRasters : list of str
        Raster files.

    Returns
    -------
    dict
        FID -> list of values (raster order).
    """
    
    from osgeo         import ogr, gdal
    from glass.pys     import obj_to_lst
    from glass.prop.df import drv_name
    
    listRasters = obj_to_lst(listRasters)
    
    shp = ogr.GetDriverByName(
        drv_name(pnt)).Open(pnt, 0)
    
    lyr = shp.GetLayer()
    
    pntDict = {}
    for feat in lyr:
        geom = feat.GetGeometryRef()
        
        x, y = geom.GetX(), geom.GetY()
        
        l = []
        for rst in listRasters:
            img = gdal.Open(rst)
            geo_transform = img.GetGeoTransform()
            band = img.GetRasterBand(1)
            
            px = int((x - geo_transform[0]) / geo_transform[1])
            py = int((y - geo_transform[3]) / geo_transform[5])
            value = band.ReadAsArray(px, py, 1, 1)
            
            l.append(list(value)[0])
            
            del img, geo_transform, band, px, py
        
        pntDict[feat.GetFID()] = l
    
    shp.Destroy()
    
    return pntDict


"""
Extract features from files
"""

def extract_random_features(inshp: str, nfeat: int | float, outshp: str, is_percentage: bool | None = None) -> str:
    """
    Write a random subset of the features of a file.

    Parameters
    ----------
    inshp : str
        Input file.
    nfeat : int or float
        Number (or percentage) of features.
    outshp : str
        Output file.
    is_percentage : bool, optional
        ``nfeat`` is a percentage.

    Returns
    -------
    str
        ``outshp``.
    """

    # Open data
    df = shp_to_obj(inshp)

    # Get number of random features
    n = int(round(nfeat * df.shape[0] / 100, 0)) if is_percentage else nfeat

    # Get random sample
    df['idx'] = df.index
    rnd = np.random.choice(df.idx, n, replace=False)

    # Filter features
    rnd_df = df[df.idx.isin(rnd)]

    rnd_df.drop('idx', axis=1, inplace=True)

    # Save result
    epsg = shp_epsg(inshp)
    return obj_to_shp(rnd_df, 'geometry', epsg, outshp)


def extract_random_features_by_val(ishp: str, refcol: str, percentage: float, out: str, out_false: str | None = None) -> tuple[str, str | None]:
    """
    Stratified random split of features: a percentage of each value of a column
    goes to one file, the rest optionally to another.

    Parameters
    ----------
    ishp : str
        Input file.
    refcol : str
        Stratification column.
    percentage : float
        Percentage selected per value.
    out : str
        Output with the selected features.
    out_false : str, optional
        Output with the remaining features.

    Returns
    -------
    tuple
        (``out``, ``out_false``).
    """

    from glass.dtt.mge.pd import merge_df
    

    df   = shp_to_obj(ishp)
    epsg = shp_epsg(ishp)

    colvalues = df[refcol].unique()

    dfs = [df[df[refcol] == v] for v in colvalues]

    trains, vals = [], []
    for _df in dfs:
        _df.reset_index(inplace=True)
        _df['idx'] = _df.index

        nfeat = int(round(percentage * _df.shape[0]/ 100.0))

        rnd = np.random.choice(_df.idx, nfeat, replace=False)

        train = _df[_df.idx.isin(rnd)]
        val   = _df[~_df.idx.isin(rnd)]

        trains.append(train)
        vals.append(val)

    otrain = merge_df(trains)
    oval   = merge_df(vals)

    obj_to_shp(otrain, 'geometry', epsg, out)

    if out_false:
        obj_to_shp(oval, 'geometry', epsg, out_false)

    return out, out_false


"""
Extract Cells from Raster
"""

def proprndcells_to_rst(inrst: str, class_proportion: dict, out_rst: str, sample_dim: int,
                        cls_sample_min: int | None = None) -> str:
    """
    Random sample of cells per class, with class sizes proportional to given
    percentages; other cells become NoData.

    Parameters
    ----------
    inrst : str
        Classified raster.
    class_proportion : dict
        Class -> percentage of the sample.
    out_rst : str
        Output raster.
    sample_dim : int
        Total number of cells to sample.
    cls_sample_min : int, optional
        Minimum number of cells per class.

    Returns
    -------
    str
        ``out_rst``.
    """

    img = gdal.Open(inrst, gdal.GA_ReadOnly)

    nd_val = img.GetRasterBand(1).GetNoDataValue()

    # Image to array
    num_ref = img.GetRasterBand(1).ReadAsArray()

    # Reshape array
    oned_ref = num_ref.reshape(num_ref.shape[0] * num_ref.shape[1])

    # Get classes in inrst array
    id_cls = list(np.unique(oned_ref))

    # Remove nodata value from id_cls
    if nd_val in id_cls:
        id_cls.remove(nd_val)
    
    # All classes in class_proportion must be in id_cls
    ks = list(class_proportion.keys())
    for k in ks:
        if k not in id_cls:
            del class_proportion[k]

    # Exclude values not in ks
    ks = list(class_proportion.keys())
    __id_cls = id_cls.copy()
    for c in __id_cls:
        if c not in ks:
            id_cls.remove(c)
    
    # Get absolute frequencies of inrst
    # Exclude no data values
    ref_sem_nd = oned_ref[oned_ref != nd_val]
    freq = np.bincount(ref_sem_nd)
    freq = freq[freq != 0]

    # Get number of cells for each class based on class_proportions
    class_cells = {c : int(round(
        class_proportion[c] * sample_dim /100, 0
    )) for c in class_proportion}

    # The n_cells for each class could not be lesser than
    # cls_sample_min
    for c in class_cells:
        if cls_sample_min:
            if class_cells[c] < cls_sample_min:
                class_cells[c] = cls_sample_min
        
        # n_cells for each class could not be larger than the class frequency
        for e in range(len(id_cls)):
            if id_cls[e] == c:
                if freq[e] < class_cells[c]:
                    class_cells[c] = freq[e]
                
                break
    
    # Get index array
    idx_ref = np.arange(oned_ref.size)

    # Get indexes for cells of each class
    idx_cls = [idx_ref[oned_ref == c] for c in id_cls]

    # Get indexes to be selected for each class
    sel_cls = [np.random.choice(
        idx_cls[e], size=class_cells[id_cls[e]],
        replace=False
    ) for e in range(len(id_cls))]

    # Create result
    res = np.zeros(oned_ref.shape, dtype=oned_ref.dtype)

    # Place selected cells in result array
    for c in range(len(id_cls)):
        res[sel_cls[c]] = id_cls[c]
    
    # Place nodata
    np.place(res, oned_ref == nd_val, nd_val)
    np.place(res, res == 0, nd_val)

    # Reshape
    res = res.reshape(num_ref.shape)

    # Save result
    obj_to_rst(res, out_rst, img.GetGeoTransform(), rst_epsg(img), noData=nd_val)

    return out_rst


def random_cells_extract(irst: str, ncells: int, orst: str) -> str:
    """
    Random sample of up to ``ncells`` cells per value; other cells become
    NoData.

    Parameters
    ----------
    irst : str
        Input raster.
    ncells : int
        Cells per value.
    orst : str
        Output raster.

    Returns
    -------
    str
        ``orst``.
    """

    img = gdal.Open(irst, gdal.GA_ReadOnly)

    nd = img.GetRasterBand(1).GetNoDataValue()

    num = img.GetRasterBand(1).ReadAsArray()

    # Reshape
    onum = num.reshape(num.shape[0] * num.shape[1])

    # Get values
    idval = list(np.unique(onum))

    # Remove NoData
    if nd in idval:
        idval.remove(nd)
    
    # Get absolute frequencies of inrst
    # Exclude no data values
    ref_sem_nd = onum[onum != nd]
    freq = np.bincount(ref_sem_nd)
    freq = freq[freq != 0]
    
    # Get index array
    idx_ref = np.arange(onum.size)

    # Get indexes for cells of each class
    idx_cls = [idx_ref[onum == c] for c in idval]

    # Get indexes to be selected for each class
    sel_val = [np.random.choice(
        idx_cls[e], size=ncells if ncells < freq[e] else freq[e],
        replace=False
    ) for e in range(len(idval))]

    # Create result
    res = np.zeros(onum.shape, dtype=onum.dtype)

    # Place selected cells in result array
    for c in range(len(idval)):
        res[sel_val[c]] = idval[c]

    # Place nodata
    np.place(res, onum == nd, nd)
    np.place(res, res == 0, nd)

    # Reshape
    res = res.reshape(num.shape)

    # Save result
    obj_to_rst(res, orst, img.GetGeoTransform(), rst_epsg(img), noData=nd)

    return orst


def split_rst_radomly(inrst: str, proportion: float | dict, random_rst: str, other_rst: str,
                      min_sample: int | None = None, absbycls: bool | None = None) -> tuple[str, str]:
    """
    Split the cells of a raster randomly into two rasters (e.g. train/test).

    Parameters
    ----------
    inrst : str
        Input raster.
    proportion : float or dict
        Proportion (or per-class value) of cells in ``random_rst``.
    random_rst : str
        Output with the selected cells.
    other_rst : str
        Output with the other cells.
    min_sample : int, optional
        Minimum selected cells per class.
    absbycls : bool, optional
        ``proportion`` holds absolute numbers per class.

    Returns
    -------
    tuple of str
        (``random_rst``, ``other_rst``).
    """

    from glass.rd.rst       import rst_to_refarray
    from glass.pys.sampling import split_binparray_randomly

    img = gdal.Open(inrst, gdal.GA_ReadOnly)

    rnum, nd, rshp = rst_to_refarray(inrst, rshp='flatten', rmnd=None)

    res, nres = split_binparray_randomly(
        rnum, nd, rshp, proportion, min_sample=min_sample,
        absvals=absbycls
    )

    # Save results
    obj_to_rst(res, random_rst, img.GetGeoTransform(), rst_epsg(img), noData=nd)
    obj_to_rst(nres, other_rst, img.GetGeoTransform(), rst_epsg(img), noData=nd)

    return random_rst, other_rst

