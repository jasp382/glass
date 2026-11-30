"""
Produce multiple rasters using multiprocessing
"""

from __future__ import annotations

import os
import pandas as pd
import re
import multiprocessing as mp

from glass.wenv.grs import grass_session
from glass.pys.oss  import cpu_cores, lst_ff
from glass.pys.oss  import fprop
from glass.pd.split import df_split

def rstfld_to_slope(rst_folder: str, dclv_folder: str, out_name: str, perc_folder: str | None = None) -> str:
    """
    Slope (degrees, and optionally percent) for every DEM of a folder, in
    parallel (one GRASS location per process).

    Parameters
    ----------
    rst_folder : str
        Folder with DEMs (numeric id in the names).
    dclv_folder : str
        Output folder for slope in degrees.
    out_name : str
        Prefix of the outputs.
    perc_folder : str, optional
        Output folder for slope in percent.

    Returns
    -------
    str
        ``dclv_folder``.
    """

    def run_slope(tid, inrsts, outfolder, oname, percentage):
        """
        Thread function
        """

        iirsts = inrsts.mdt.tolist()

        # Start GRASS GIS Session
        loc_name = f'thread_{str(tid)}'
        gbase = grass_session(outfolder, loc=loc_name, srs=iirsts[0])

        from glass.it.rst   import rst_to_grs, grs_to_rst
        from glass.rst.surf.grs import slope
        from glass.wenv.grs import rst_to_region

        for rst in iirsts:
            # Import data
            mdt = rst_to_grs(rst, fprop(rst, 'fn'))

            # Set region
            rst_to_region(mdt)

            # Get ID in name
            mdt_id = re.search(r'\d+', mdt).group()

            # Get slope
            if percentage:
                slope_perc = slope(
                    mdt, f"pp_{oname}_{mdt_id}",
                    data='percent'
                )
            
            slope_degr = slope(
                mdt, f"{oname}_{mdt_id}", data='degrees'
            )

            # Export
            if percentage:
                grs_to_rst(slope_perc, os.path.join(
                    percentage, slope_degr + '.tif'
                ))
            
            grs_to_rst(slope_degr, os.path.join(
                outfolder, slope_degr + '.tif'
            ))
    
    # List Rasters
    rsts = pd.DataFrame(
        lst_ff(rst_folder, file_format='.tif'),
        columns=['mdt']
    )

    # Split rasters by threads
    ncpu = cpu_cores()

    dfs = df_split(rsts, ncpu)

    # Run slope using multiprocessing
    thrds = [mp.Process(
        target=run_slope, name=f"th_{str(i)}",
        args=(i+1, dfs[i], dclv_folder, out_name, perc_folder)
    ) for i in range(len(dfs))]

    for t in thrds:
        t.start()
    
    for t in thrds:
        t.join()

    return dclv_folder



def rstfld_to_aspect(rst_folder: str, expo_folder: str, oname: str) -> str:
    """
    Aspect for every DEM of a folder, in parallel.

    Parameters
    ----------
    rst_folder : str
        Folder with DEMs.
    expo_folder : str
        Output folder.
    oname : str
        Prefix of the outputs.

    Returns
    -------
    str
        ``expo_folder``.
    """

    def run_aspect(tid, inrsts, outfolder, oname):
        iirsts = inrsts.mdt.tolist()
    
        # Create GRASS GIS location
        loc_name = f'thread_{str(tid)}'
        gbase = grass_session(outfolder, loc=loc_name, srs=iirsts[0])
    
        from glass.it.rst       import rst_to_grs, grs_to_rst
        from glass.rst.surf.grs import aspect
        from glass.wenv.grs     import rst_to_region
    
        for rst in iirsts:
            # Import data
            mdt = rst_to_grs(rst, fprop(rst, 'fn'))
    
            # Set region
            rst_to_region(mdt)
        
            # Get ID in name
            mdt_id = re.search(r'\d+', mdt).group()
    
            # Get aspect
            rst_aspect = aspect(mdt, f"{oname}_{mdt_id}", from_north=True)
    
            # Export
            grs_to_rst(rst_aspect, os.path.join(outfolder, rst_aspect + '.tif'))
    
    # List Rasters
    rsts = pd.DataFrame(lst_ff(rst_folder, file_format='.tif'), columns=['mdt'])

    # Split rasters by threads
    ncpu = cpu_cores()

    dfs = df_split(rsts, ncpu)

    # Run slope using multiprocessing
    thrds = [mp.Process(
        target=run_aspect, name=f'th_{str(i)}',
        args=(i+1, dfs[i], expo_folder, oname)
    ) for i in range(len(dfs))]

    for t in thrds:
        t.start()

    for t in thrds:
        t.join()

    return expo_folder

