"""
Satellite imagery tools.
"""

from __future__ import annotations




def lst_s2img_by_band(folder: str, bname: str | None = None, fformat: str | None = None) -> dict[str, dict[str, str]]:
    """
    List the Sentinel-2 band files of each sub-folder (image) of a folder.

    Parameters
    ----------
    folder : str
        Folder with one sub-folder per image.
    bname : str, optional
        Only sub-folders whose name contains this text.
    fformat : str, optional
        Extension (``'.tif'``).

    Returns
    -------
    dict
        Sub-folder -> {band: file}.
    """

    from glass.pys.oss import lst_folders_subfiles
    from glass.cons.sat import get_lwibands

    fformat = '.tif' if not fformat else fformat

    imgs = lst_folders_subfiles(folder, filter_folder=bname, files_format=fformat)

    bandmap = get_lwibands()

    for f in imgs:
        d = {}

        for b in imgs[f]:
            for k in bandmap:
                if k in b:
                    d[k] = b
        
        imgs[f] = d
    
    return imgs

