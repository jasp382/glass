"""
Algebra tools
"""

from __future__ import annotations

import os
import numpy as np
from osgeo import gdal

from glass.pys      import execmd
from glass.prop.img import rst_epsg, get_nd
from glass.wt.rst   import obj_to_rst


def gdal_mapcalc(expression: str, exp_val_paths: dict[str, str], outRaster: str, template_rst: str, outNodata: int | float = -99999) -> str:
    """
    Evaluate a map-algebra expression over rasters with NumPy
    (``py_expression_eval``).

    Parameters
    ----------
    expression : str
        Expression with variables, e.g. ``'(a - b) / (a + b)'``.
    exp_val_paths : dict of {str: str}
        Variable -> raster file (same grid).
    outRaster : str
        Output raster.
    template_rst : str
        Raster whose grid is used for the output.
    outNodata : int or float, default -99999
        Output NoData; cells NoData in any input get it.

    Returns
    -------
    str
        ``outRaster``.
    """
    
    from py_expression_eval import Parser
    
    parser = Parser()
    
    EXPRESSION = parser.parse(expression)
    
    evalValue, noDatas = {}, {}

    gtrans, epsg = None, None

    for x in EXPRESSION.variables():
        img = gdal.Open(exp_val_paths[x])

        if not gtrans:
            gtrans = img.GetGeoTransform()
        
        if not epsg:
            epsg = rst_epsg(img)
        
        arr = img.ReadAsArray().astype(float)
        
        evalValue[x] = arr
        noDatas[x]   = get_nd(img)
    
    result = EXPRESSION.evaluate(evalValue)
    
    for v in noDatas:
        np.place(result, evalValue[v]==noDatas[v], outNodata)
    
    # Write output and return
    
    return obj_to_rst(result, outRaster, template_rst, noData=outNodata)


def grsrstcalc(expression: str, result: str, ascmd: bool | None = None) -> str:
    """
    GRASS GIS raster calculator (``r.mapcalc``).

    Parameters
    ----------
    expression : str
        Map-algebra expression.
    result : str
        Output GRASS raster.
    ascmd : bool, optional
        Run as a shell command.

    Returns
    -------
    str
        ``result``.
    """

    if not ascmd:
        from grass.pygrass.modules import Module

        rc = Module(
            'r.mapcalc',
            f'{result} = {expression}',
            overwrite=True, run_=False, quiet=True
        )

        rc()
    
    else:
        rcmd = execmd((
            f"r.mapcalc \"{result} = {expression}\" "
            "--overwrite --quiet"
        ))
    
    return result


def gdalrstcalc(irsts: dict[str, str], expression: str, result: str, odtype: str | None = None) -> str:
    """
    GDAL raster calculator (``gdal_calc.py``).

    Parameters
    ----------
    irsts : dict of {str: str}
        Letter (``A``, ``B``...) -> raster file.
    expression : str
        Expression using the letters.
    result : str
        Output raster.
    odtype : str, optional
        Output type (e.g. ``'Float32'``).

    Returns
    -------
    str
        ``result``.
    """

    irsts_str = " ".join([f"-{k} {irsts[k]}" for k in irsts])

    otype = "" if not odtype else f' --type={odtype}'

    cmd = (
        f"gdal_calc.py {irsts_str} --outfile={result} "
        f"--calc=\"{expression}\"{otype}"
    )

    ocmd = execmd(cmd)

    return result


def rstcalc(expression: str, output: str, api: str = 'saga', grids: list[str] | None = None) -> str:
    """
    Raster calculator.

    Parameters
    ----------
    expression : str
        Expression (SAGA: ``g1``, ``g2``... for ``grids``; GRASS: raster names).
    output : str
        Output raster (file for SAGA, GRASS raster otherwise).
    api : str, default 'saga'
        ``'saga'``, ``'grass'`` or ``'pygrass'``.
    grids : list of str, optional
        Input grids (SAGA).

    Returns
    -------
    str
        ``output``.

    Raises
    ------
    ValueError
        If ``api`` is unknown.
    """

    import os
    from glass.pys.oss import fprop
    
    if api == 'saga':
        # Using SAGA GIS
        from glass.it.rst import saga_to_tif
        
        SAGA_RASTER = os.path.join(
            os.path.dirname(output),
            f"sag_{fprop(output, 'fn')}.sgrd"
        )
        
        cmd = (
            f"saga_cmd grid_calculus 1 -FORMULA \"{expression}\" "
            f"-GRIDS \"{';'.join(grids)}\" "
            f"-RESULT {SAGA_RASTER} -RESAMPLING 0"
        )
        
        outcmd = execmd(cmd)
        
        # Convert to tiff
        saga_to_tif(SAGA_RASTER, output)
    
    elif api == 'grass' or api == "pygrass":
        from glass.wenv.grs import grass_session
        from glass.pys      import obj_to_lst
        from glass.pys.tm   import now_as_str
        
        or_name = fprop(output, 'fn')

        ws, loc = os.path.dirname(output), now_as_str()

        rsts = obj_to_lst(grids)

        gb = grass_session(ws, loc=loc, srs=rsts[0])

        from glass.it.rst import rst_to_grs, grs_to_rst

        # Import rsts
        grsts = [rst_to_grs(r) for r in rsts]

        # Do the math
        out = grsrstcalc(
            expression, or_name,
            ascmd=True if api == "grass" else None
        )

        # Export
        grs_to_rst(or_name, output, as_cmd=None, dtype="Float32")
    
    else:
        raise ValueError(f"{api} is not available!")
    
    return output


"""
Expression's
"""

def repnd_by_rstval(ref_rst: str, val_rst: str, out_rst: str) -> str:
    """
    Fill the NoData cells of a raster with the values of another raster (same
    grid).

    Parameters
    ----------
    ref_rst : str
        Raster with gaps.
    val_rst : str
        Raster with the fill values.
    out_rst : str
        Output raster.

    Returns
    -------
    str
        ``out_rst``.
    """

    # TODO check if shape of two rasters are the same

    # Open Rasters and Get data as array
    refsrc = gdal.Open(ref_rst, gdal.GA_ReadOnly)
    popsrc = gdal.Open(val_rst, gdal.GA_ReadOnly)

    nd_val = refsrc.GetRasterBand(1).GetNoDataValue()
    nd_pop = refsrc.GetRasterBand(1).GetNoDataValue()

    refnum = refsrc.GetRasterBand(1).ReadAsArray()
    popnum = popsrc.GetRasterBand(1).ReadAsArray()

    # Replace NoData Values
    np.copyto(refnum, popnum, where=refnum==nd_val)

    # Export to file
    obj_to_rst(
        refnum, out_rst,
        refsrc.GetGeoTransform(), rst_epsg(refsrc),
        noData=nd_pop
    )

    return out_rst



def cells_with_changes_to_null(folder: str, orst: str, ndval: int | float = 0, rst_format: str = '.tif') -> str:
    """
    Keep only the cells with the same value in all rasters of a folder; cells
    that change become NoData (GRASS GIS).

    Parameters
    ----------
    folder : str
        Folder with rasters (same grid).
    orst : str
        Output raster.
    ndval : int or float, default 0
        Output NoData.
    rst_format : str, default '.tif'
        Extension of the rasters.

    Returns
    -------
    str
        ``orst``.
    """

    from glass.pys.oss  import lst_ff
    from glass.pys.tm   import now_as_str
    from glass.wenv.grs import grass_session
    from glass.it.rst   import rst_to_grs, grs_to_rst
    #from glass.rst.alg import grsrstcalc
    from glass.prop.rst import rst_dtype

    # List rasters in folder
    irsts = lst_ff(folder, file_format=rst_format)

    # Get Rasters Data type
    dtype = np.dtype(rst_dtype(irsts[0]))

    # Create GRASS GIS Location
    ws = os.path.dirname(orst)
    loc = f"loc_{now_as_str(utc=True)}"
    gb = grass_session(ws, loc=loc, srs=irsts[0])

    # Import data to GRASS GIS
    grst = [rst_to_grs(r) for r in irsts]

    # ID Null Cells
    expres = []

    for i in range(len(grst)):
        if not i:
            expres.append(grst[i])
            continue

        exp = f'if({grst[i-1]} == {grst[i]}, {grst[i]}, null())'

        tres = grsrstcalc(exp, f'res_{str(i)}')

        expres.append(tres)

    fres = expres[-1]

    # Export result
    grs_to_rst(fres, orst, dtype=dtype.name, nodata=ndval)

    return orst

