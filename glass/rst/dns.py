"""
Density tools
"""

from __future__ import annotations

from glass.pys  import execmd


def kernel_density(pnt_feat: str, popField: str, radius: float, template: str, outRst: str) -> str:
    """
    Kernel density of points weighted by a field, on the grid of a template
    raster (SAGA ``grid_gridding 6``).

    Parameters
    ----------
    pnt_feat : str
        Point file.
    popField : str
        Weight column.
    radius : float
        Kernel radius.
    template : str
        Template raster (extent and cell size).
    outRst : str
        Output raster.

    Returns
    -------
    str
        ``outRst``.
    """
    
    import os
    from glass.it.rst   import saga_to_tif
    from glass.prop.rst import rst_ext, rst_cellsize
    from glass.pys .oss import fprop
    
    left, right, bottom, top = rst_ext(template)
    cellsize = rst_cellsize(template)
    
    SAGA_RASTER = os.path.join(
        os.path.dirname(outRst),
        f'saga_{fprop(outRst, "fn")}.sgrd'
    )
    
    cmd = (
        f"saga_cmd grid_gridding 6 -POINTS {pnt_feat} -POPULATION {popField} "
        f"-RADIUS {str(radius)} -TARGET_DEFINITION 0 -TARGET_USER_SIZE {str(abs(cellsize))} "
        f"-TARGET_USER_XMIN {str(left)} -TARGET_USER_XMAX {str(right)} "
        f"-TARGET_USER_YMIN {str(bottom)} -TARGET_USER_YMAX {str(top)} "
        f"-TARGET_OUT_GRID {SAGA_RASTER}"
    )
    
    outcmd = execmd(cmd)
    
    # Convert to tiff
    saga_to_tif(SAGA_RASTER, outRst)
    
    return outRst


def loop_kernel_density(points: dict[str, dict[str, str]], radius: list[float], template: str) -> None:
    """
    Run :func:`kernel_density` for several point files and radii.

    Parameters
    ----------
    points : dict
        Point file -> ``{'FIELD': weight column, 'OUTPUT_FOLDER': folder}``.
    radius : list of float
        Radii.
    template : str
        Template raster.
    """
    
    import os
    
    for shp in points:
        for rad in radius:
            kernel_density(
                shp, points[shp]["FIELD"], rad, template, 
                os.path.join(
                    points[shp]["OUTPUT_FOLDER"],
                    f'{os.path.splitext(os.path.basename(shp))[0]}_{str(rad)}.tif'
                )
            )


def kernel_density_for_field(points: str, fields: str | list[str], radius: float, folderoutput: str, template: str) -> None:
    """
    Run :func:`kernel_density` once per weight field.

    Parameters
    ----------
    points : str
        Point file.
    fields : str or list of str
        Weight columns.
    radius : float
        Kernel radius.
    folderoutput : str
        Output folder.
    template : str
        Template raster.

    Raises
    ------
    ValueError
        If ``fields`` is empty.
    """
    
    import os; from glass.pys  import obj_to_lst
    
    fields = obj_to_lst(fields)
    
    if not fields: raise ValueError('fields value is not valid')
    
    for field in fields:
        kernel_density(
            points, field, radius, template,
            os.path.join(
                folderoutput,
                os.path.splitext(os.path.basename(points))[0] + '_{}.tif'.format(field)
            )
        )

