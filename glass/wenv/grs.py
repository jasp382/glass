"""
Start GIS Sessions
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any



import os
import sys
import subprocess
from glass.pys     import execmd
from glass.pys.oss import del_folder

# GRASS 8+ installs a version-less start script
GRASS_BIN = 'grass'

def start_grass_linux_newLocation(gisdb: str, location: str, srs: int | str | None = None,
                                  grassBin: str | None = None, overwrite: bool = True) -> str:
    """
    Prepare the environment for GRASS GIS 7 on Linux and create a new location
    (legacy approach; prefer :func:`grass_session`).

    Parameters
    ----------
    gisdb : str
        GRASS GIS database folder.
    location : str
        Name of the location to create.
    srs : int or str, optional
        EPSG code or file whose SRS defines the location.
    grassBin : str, optional
        GRASS executable (``'grass76'`` if omitted).
    overwrite : bool, default True
        Delete the location first if it exists.

    Returns
    -------
    str
        GISBASE folder of the GRASS installation.

    Raises
    ------
    ValueError
        If the location exists and ``overwrite`` is False, or it was not
        created.
    """
    
    location_path = os.path.join(gisdb, location)
    
    # Delete location if exists
    if os.path.exists(location_path):
        if overwrite:
            del_folder(location_path)
        
        else:
            raise ValueError('GRASS GIS 7 Location already exists')
    
    grassbin = grassBin if grassBin else GRASS_BIN
    startcmd = grassbin + ' --config path'
    
    outcmd = execmd(startcmd)
    
    gisbase = outcmd.strip('\n')
    # Set GISBASE environment variable
    os.environ['GISBASE'] = gisbase
    # the following not needed with trunk
    os.environ['PATH'] += os.pathsep + os.path.join(gisbase, 'extrabin')
    # add path to GRASS addons
    home = os.path.expanduser("~")
    os.environ['PATH'] += os.pathsep + os.path.join(home, '.grass7', 'addons', 'scripts')    
    # define GRASS-Python environment
    gpydir = os.path.join(gisbase, "etc", "python")
    sys.path.append(gpydir)
    
    if type(srs) == int:
        srs = str(srs)
        startcmd = '{} -c epsg:{} -e {}'
    
    elif type(srs) == str:
        startcmd = '{} -c {} -e {}'
    
    else:
        srs = ""
        startcmd = '{}{} -e {}'
    
    outcmd = execmd(startcmd.format(
        grassbin, srs, location_path
    ))
    
    # Set GISDBASE environment variable
    os.environ['GISDBASE'] = gisdb
    
    # See if there is location
    if not os.path.exists(location_path):
        raise ValueError('NoError, but location is not created')
    
    return gisbase


def start_grass_linux_existLocation(gisdb: str, grassBin: str | None = None) -> str:
    """
    Prepare the environment for GRASS GIS 7 on Linux to use an existing database
    (legacy approach).

    Parameters
    ----------
    gisdb : str
        GRASS GIS database folder.
    grassBin : str, optional
        GRASS executable (``GRASS_BIN`` if omitted).

    Returns
    -------
    str
        GISBASE folder.
    """
    
    grassbin = grassBin if grassBin else GRASS_BIN
    startcmd = grassbin + ' --config path'
    
    outcmd = execmd(startcmd)
    
    gisbase = outcmd.strip('\n')
    # Set GISBASE environment variable
    os.environ['GISBASE'] = gisbase
    # the following not needed with trunk
    os.environ['PATH'] += os.pathsep + os.path.join(gisbase, 'extrabin')
    # add path to GRASS addons
    home = os.path.expanduser("~")
    os.environ['PATH'] += os.pathsep + os.path.join(home, '.grass7', 'addons', 'scripts')
    # define GRASS-Python environment
    gpydir = os.path.join(gisbase, "etc", "python")
    sys.path.append(gpydir)
    
    # Set GISDBASE environment variable
    os.environ['GISDBASE'] = gisdb
    
    return gisbase


def start_grass_win_newLocation(gisdb: str, location: str, srs: int | str | None = None,
                                grassBin: str | None = None, overwrite: bool = True) -> str:
    """
    Prepare the environment for GRASS GIS 7 on Windows and create a new location
    (legacy approach). The GRASS folder must be in the PATH and have no spaces.

    Parameters
    ----------
    gisdb : str
        GRASS GIS database folder.
    location : str
        Name of the location to create.
    srs : int or str, optional
        EPSG code or file whose SRS defines the location.
    grassBin : str, optional
        GRASS executable (``GRASS_BIN`` if omitted).
    overwrite : bool, default True
        Delete the location first if it exists.

    Returns
    -------
    str
        GISBASE folder.

    Raises
    ------
    ValueError
        If the location exists and ``overwrite`` is False, or it was not
        created.
    """
    
    # define database location
    location_path = os.path.join(gisdb, location)
    
    # Delete location if exists
    if os.path.exists(location_path):
        if overwrite:
            del_folder(location_path)
        
        else:
            raise ValueError(
                'GRASS GIS 7 Location already exists'
            )
    
    # the path to grass can't have white spaces
    grassbin = grassBin if grassBin else GRASS_BIN
    startcmd = grassbin + ' --config path'
    outcmd = execmd(startcmd)
    
    # Set GISBASE environment variable
    gisbase = outcmd.strip().split('\r\n')[0]
    os.environ['GRASS_SH'] = os.path.join(gisbase, 'msys', 'bin', 'sh.exe')
    os.environ['GISBASE'] = gisbase
    # define GRASS-Python environment
    gpydir = os.path.join(gisbase, "etc", "python")
    sys.path.append(gpydir)
    
    # Define Command
    if type(srs) == int:
        srs = str(srs)
        startcmd = '{} -c epsg:{} -e {}'
    
    elif type(srs) == str:
        startcmd = '{} -c {} -e {}'
    
    else:
        startcmd = '{}{} -e {}'
    
    # open grass
    outcmd = execmd(startcmd.format(
        grassbin, srs, location_path))
    
    # Set GISDBASE environment variable
    os.environ['GISDBASE'] = gisdb
    
    # See if there is location
    if not os.path.exists(location_path):
        raise ValueError('NoError, but location is not created')
    
    return gisbase


def start_grass_win_exisLocation(gisdb: str, grassBin: str | None = None) -> str:
    """
    Prepare the environment for GRASS GIS 7 on Windows to use an existing
    database (legacy approach).

    Parameters
    ----------
    gisdb : str
        GRASS GIS database folder.
    grassBin : str, optional
        GRASS executable.

    Returns
    -------
    str
        GISBASE folder.
    """
    
    grassbin = grassBin if grassBin else GRASS_BIN
    startcmd = grassBin + ' --config path'
    outcmd   = execmd(startcmd)
    
    # Set GISBASE environment variable
    gisbase = outcmd.strip().split('\r\n')[0]
    os.environ['GRASS_SH'] = os.path.join(gisbase, 'msys', 'bin', 'sh.exe')
    os.environ['GISBASE'] = gisbase
    # define GRASS-Python environment
    gpydir = os.path.join(gisbase, "etc", "python")
    sys.path.append(gpydir)
    
    # Set GISDBASE environment variable
    os.environ['GISDBASE'] = gisdb
    
    return gisbase


def run_grass(workspace: str, grassBIN: str = GRASS_BIN, location: str | None = None,
              srs: int | str | None = None) -> str:
    """
    Prepare the environment for GRASS GIS 7 on Linux or Windows, creating the
    location if needed (legacy approach; prefer :func:`grass_session`).

    Parameters
    ----------
    workspace : str
        GRASS GIS database folder.
    grassBIN : str, optional
        GRASS executable.
    location : str, optional
        Location to use; created if it does not exist.
    srs : int or str, optional
        EPSG code or file for a new location.

    Returns
    -------
    str
        GISBASE folder.

    Raises
    ------
    ValueError
        If the operating system is not supported.
    """
    
    from glass.pys.oss import os_name
    
    __os = os_name()
    
    if location:
        from glass.pys.oss import lst_fld
        
        # Check if location exists
        flds = lst_fld(workspace, name=True)
        
        if location in flds:
            base = start_grass_linux_existLocation(
                workspace, grassBin=grassBIN
            ) if __os == 'Linux' else start_grass_win_exisLocation(
                workspace, grassBin=grassBIN)
        
        else:
            base = start_grass_linux_newLocation(
                workspace, location, srs=srs, grassBin=grassBIN
            ) if __os == 'Linux' else start_grass_win_newLocation(
                workspace, location, srs=srs, grassBin=grassBIN
            ) if __os == 'Windows' else None
    
    else:
        base = start_grass_linux_existLocation(
            workspace, grassBin=grassBIN
        ) if __os == 'Linux' else start_grass_win_exisLocation(
            workspace, grassBin=grassBIN
        )
    
    if not base:
        raise ValueError('Could not identify operating system')
    
    return base


def grass_session(ws: str, loc: str | None = None, srs: int | str | None = None) -> Any:
    """
    Create a GRASS GIS project (location) and start a session in its PERMANENT
    mapset. Requires GRASS GIS 8.4+ (``grass`` on the PATH). After this call,
    modules that use GRASS can be imported.

    Parameters
    ----------
    ws : str
        GRASS GIS database folder.
    loc : str, optional
        Project name.
    srs : int or str, optional
        EPSG code or file whose SRS defines the project.

    Returns
    -------
    grass.script.setup.SessionHandle
        Session handle (call ``finish()`` to close it).

    Examples
    --------
    >>> grass_session("/tmp/grassdb", loc="work", srs=3763)
    """

    sys.path.append(
        subprocess.check_output(["grass", "--config", "python_path"], text=True).strip()
    )

    import grass.script as gs

    gs.create_project(
        ws, name=loc,
        epsg=str(srs) if type(srs) == int else None,
        filename=srs if type(srs) == str else None
    )

    newproj = gs.setup.init(ws, loc, 'PERMANENT')

    return newproj


"""
Manage regions
"""

def rst_to_region(__raster: str) -> None:
    """
    Set the GRASS GIS region to the extent and resolution of a raster.

    Parameters
    ----------
    __raster : str
        GRASS raster name.
    """
    from grass.pygrass.modules import Module
    
    r = Module(
        "g.region", raster=__raster, run_=False, quiet=True
    )
    
    r()


def shp_to_region(shp: str, cellsize: float | None = None) -> None:
    """
    Set the GRASS GIS region to the extent of a vector.

    Parameters
    ----------
    shp : str
        GRASS vector name.
    cellsize : float, optional
        Region resolution.
    """

    from grass.pygrass.modules import Module

    r = Module("g.region", vector=shp, res=cellsize, run_=False, quiet=True)

    r()


def align_region(raster: str) -> None:
    """
    Align the GRASS GIS region with the cells of a raster.

    Parameters
    ----------
    raster : str
        GRASS raster name.
    """

    from grass.pygrass.modules import Module

    r = Module("g.region", align=raster, run_=False, quiet=True)

    r()


"""
Delete GIS Files
"""


def del_rst(rstname: str | list[str], ascmd: bool = True) -> int:
    """
    Delete GRASS GIS rasters (``g.remove -f``).

    Parameters
    ----------
    rstname : str or list of str
        Raster name(s).
    ascmd : bool, default True
        Run as a shell command instead of through ``pygrass``.

    Returns
    -------
    int
        Always 1.
    """

    from glass.pys import obj_to_lst

    rstname = obj_to_lst(rstname)

    if not ascmd:
        from grass.pygrass.modules import Module

        add = Module(
            "g.remove", type='raster', name=rstname,
            quiet=True, run_=False, flags='f'
        )
        add()
    
    else:
        from glass.pys import execmd

        rcmd = execmd((
            "g.remove -f type=raster "
            f"name={','.join(rstname)} --quiet"
        ))
    
    return 1
