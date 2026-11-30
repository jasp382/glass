"""
Split Raster's into tiles
"""

from __future__ import annotations

import os
from osgeo import gdal


def nrsts_fm_rst(rst: str, rows: int, cols: int, out_fld: str, bname: str) -> list[str]:
    """
    Create tile rasters (value 1) covering the extent of a raster, each with at
    most ``rows`` x ``cols`` cells.

    Parameters
    ----------
    rst : str
        Input raster.
    rows : int
        Maximum rows per tile.
    cols : int
        Maximum columns per tile.
    out_fld : str
        Output folder.
    bname : str
        Prefix of the tiles (``<bname>_<row><col>.tif``).

    Returns
    -------
    list of str
        Tile rasters.
    """

    from glass.prop.img      import rst_epsg
    from glass.dtt.rst.torst import ext_to_rst

    # Open Raster
    img = gdal.Open(rst, gdal.GA_ReadOnly)

    # Get EPSG
    epsg = rst_epsg(img)

    # Get raster cellsize
    tlx, csx, xr, tly, yr, csy = img.GetGeoTransform()

    # Get Raster cols and Rows
    rrows, rcols = img.RasterYSize, img.RasterXSize

    # Get Raster max X and min Y (bottom right)
    rmax_x = tlx + (rcols * csx)
    rmin_y = tly + (rrows * csy)

    # Get Number of rasters to be created
    nr_rows = int(rrows / rows)
    nr_rows = nr_rows if nr_rows == rrows / rows else nr_rows + 1
    nr_cols = int(rcols / cols)
    nr_cols = nr_cols if nr_cols == rcols / cols else nr_cols + 1

    # Create new rasters
    newrst = []
    for i in range(nr_rows):
        # TopLeft Y
        _tly = tly + ((rows * csy) * i)

        # BottomRight Y
        _bry = _tly + (csy * rows)

        # If fishnet min y is lesser than raster min_y
        # Use raster min_y
        if _bry < rmin_y:
            _bry = rmin_y
        
        for e in range(nr_cols):
            # TopLeft X
            _tlx = tlx + ((cols * csx) * e)

            # Bottom Right X
            _brx = _tlx + (csx * cols)

            # If fishnet max x is greater than raster max_x
            # Use raster max_x
            if _brx > rmax_x:
                _brx = rmax_x
            
            # Create Raster
            nrst = ext_to_rst(
                (_tlx, _tly), (_brx, _bry),
                os.path.join(out_fld, f"{bname}_{str(i)}{str(e)}.tif"),
                cellsize=csx, epsg=epsg, rstvalue=1
            )

            newrst.append(nrst)
    
    return newrst




def split_raster_by_window(rst: str, ntile_rows: int, ntile_cols: int, out_fld: str) -> list[str]:
    """
    Split a raster into tiles of a given size (``gdal_translate -srcwin``).

    Parameters
    ----------
    rst : str
        Input raster.
    ntile_rows : int
        Rows per tile.
    ntile_cols : int
        Columns per tile.
    out_fld : str
        Output folder.

    Returns
    -------
    list of str
        Tiles (``<name>_r<i>c<j>``).
    """

    from glass.pys     import execmd
    from glass.pys.oss import fprop
    from glass.prop.df import drv_name

    # Open Raster
    img = gdal.Open(rst, gdal.GA_ReadOnly)

    # Get Raster cols and Rows
    rrows, rcols = img.RasterYSize, img.RasterXSize

    # Driver
    drv = drv_name(rst)

    # Basename
    fp = fprop(rst, ['ff', 'fn'])
    fn, ff = fp['filename'], fp['fileformat']

    # Create new subrasters
    nc = 0
    res = []
    for c in range(0, rcols, ntile_cols):
        nr = 0
        for r in range(0, rrows, ntile_rows):
            outrst = os.path.join(
                out_fld,
                f'{fn}_r{str(nr)}c{str(nc)}{ff}'
            )
            cmd = (
                f'gdal_translate -of {drv} '
                f'-srcwin {str(c)} {str(r)} '
                f'{str(ntile_cols)} {str(ntile_rows)} '
                f'{rst} {outrst}'
            )

            rcmd = execmd(cmd)

            res.append(outrst)

            nr += 1
        
        nc += 1
    
    return res

